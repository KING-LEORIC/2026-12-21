# 실행 경로 설정 및 상위 패키지 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산 및 상위 디렉터리 탐색용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 파생 특성 유한성 및 부동소수점 근사 비교용 수치 연산 라이브러리
import numpy as np

# 데이터프레임 정렬·비교 및 검사 결과 CSV 직렬화용 라이브러리
import pandas as pd

# 공통 경로·입출력·무결성 해시 유틸리티 모듈
# - output : 단계별 산출물 저장 디렉터리 경로 반환
# - save_csv : DataFrame CSV 파일 저장
# - sha256 : 파일 무결성 검증용 해시값 계산
# - write_json : 딕셔너리 JSON 직렬화 저장
from common.config import output, save_csv, sha256, write_json

# 파이프라인 단계 컨텍스트 및 이력 관리 모듈
# - begin_stage : 현재 단계 시작 기록
# - get_context : 스키마·원천 데이터 등 실행 컨텍스트 조회
# - load_stage : 이전 단계 산출물 로드
# - record_stage : 현재 단계 완료 산출물 매니페스트 기록
from common.context import begin_stage, get_context, load_stage, record_stage

# 공통 행 단위 유효성 검사 모듈
# - row_checks : 필수값 결측·수치 유효성·레이블 유효성 마스크 반환
from common.validation import row_checks

# 최종 품질 판정 모듈
# - decide : Rule 검사 결과 기반 pass/review_required/failed 판정
from quality_gate import decide

"""
7교시 품질 대조 및 검증 모듈
- 품질관리 계획서의 Rule ID(COM/VAL/UNI/CON/REC/ACC)와 실제 가공 결과 대조
- 행 수·해시·sample_id 완전성 및 파생 특성 수식 일치 여부 검증
- 최종 판정 결과 JSON 및 세부 항목 CSV 저장
"""


def assess(ctx, clean, rejected, candidates, processed):
    """
    원천·정제·격리·가공 데이터에 대한 Rule ID별 품질 검사 수행 및 종합 리포트 딕셔너리 반환
    """
    s = ctx.schema
    raw = ctx.raw
    checks = []

    def rule(rule_id, metric, expected, actual, passed=None, review=False):
        """
        개별 검사 결과를 통일된 스키마(rule_id, metric, expected, actual, status)로 누적 기록
        """
        # 미검증(None)·통과·실패 상태 분기 및 수동 검토 우선 덮어쓰기
        status = "not_checked" if passed is None else ("pass" if passed else "failed")
        if review:
            status = "review_required"
        checks.append(
            {
                "rule_id": rule_id,
                "metric": metric,
                "expected": expected,
                "actual": actual,
                "status": status,
            }
        )

    # 가공 결과의 필수 열을 기준으로 결측·수치·레이블 유효성 마스크 산출
    x, complete, valid_value, valid_label = row_checks(processed[s["required"]], s)
    n = len(processed)
    # 0행 데이터가 전체 통과로 오판되는 상황 방지
    rule(
        "COM-001",
        "required_missing_rows",
        0,
        int((~complete).sum()),
        bool(n and complete.all()),
    )

    # 다른 마스크와 혼동하지 않도록 valid_value 참 행만 정수 집계
    valid_rows = int(valid_value.sum())
    rule("VAL-001", "valid_numeric_rows", n, valid_rows, bool(n and valid_value.all()))
    rule(
        "VAL-002",
        "valid_label_rows",
        n,
        int(valid_label.sum()),
        bool(n and valid_label.all()),
    )

    # 측정값이 동일해도 행 식별자(sample_id) 중복 여부는 별도 유일성 규칙으로 검증
    unique = bool(processed.sample_id.is_unique)
    rule("UNI-001", "sample_id_unique", True, unique, unique and n > 0)
    # 중복 값 후보가 1건이라도 존재하면 자동 통과 대신 검토 필요 상태로 승격
    rule(
        "UNI-001",
        "same_value_candidates",
        "검토 대상",
        len(candidates),
        True,
        review=len(candidates) > 0,
    )

    # 스키마에 lookup 매핑이 정의된 경우에만 레이블-품종명 일관성 검사 수행
    if s.get("lookup"):
        expected = processed[s["label"]].map({r["key"]: r["name"] for r in s["lookup"]})
        matches = processed[s["lookup_field"]].eq(expected) & expected.notna()
        rule(
            "CON-001",
            "label_mapping_matches",
            n,
            int(matches.sum()),
            bool(n and matches.all()),
        )
    else:
        rule("CON-001", "label_mapping", "해당 없음", "not_applicable", True)

    # 원천=정제+격리, 정제=가공 행 수 등식 확인 및 빈 데이터(0행) 통과 차단
    counts_ok = len(raw) == len(clean) + len(rejected) and len(clean) == n and n > 0
    rule(
        "REC-001", "row_reconciliation", len(raw), len(clean) + len(rejected), counts_ok
    )
    # 분석 중 원천 파일 훼손·변조 여부 탐지
    source_ok = sha256(ctx.source) == ctx.source_hash
    rule("REC-001", "source_sha256_unchanged", True, source_ok, source_ok)

    # 행 수 일치만으로 놓칠 수 있는 ID 누락·중복·교체 오류 방지용 집합 대조
    cids = set(clean.sample_id)
    rids = set(rejected.sample_id)
    pids = set(processed.sample_id)
    expected_ids = set(range(1, len(raw) + 1))
    disjoint = cids.isdisjoint(rids)
    complete_ids = (cids | rids) == expected_ids
    unique_ids = clean.sample_id.is_unique and rejected.sample_id.is_unique
    ids_ok = disjoint and complete_ids and unique_ids and cids == pids
    rule("REC-001", "source_id_coverage", True, bool(ids_ok), bool(ids_ok))

    # 파생 특성 추가 과정에서 기존 정제 측정값이 변형되지 않았는지 허용오차 내 정밀 대조
    base_ok = False
    try:
        pd.testing.assert_frame_equal(
            clean.sort_values("sample_id")[["sample_id"] + s["required"]].reset_index(
                drop=True
            ),
            processed.sort_values("sample_id")[
                ["sample_id"] + s["required"]
            ].reset_index(drop=True),
            check_dtype=False,
            rtol=1e-9,
            atol=1e-10,
        )
        base_ok = True
    except AssertionError:
        pass
    rule("CON-001", "cleaned_values_preserved", True, base_ok, base_ok)

    # 스키마 정의 연산식으로 기대값을 재계산해 실제 파생 열과 행별 정합성 검증
    for f in s["features"]:
        a, b = processed[f["left"]], processed[f["right"]]
        if f["op"] == "mul":
            expected = a * b
        elif f["op"] == "div":
            # 0 나눗셈으로 인한 무한대 발생을 NaN으로 치환해 유한성 검사에서 차단
            expected = a / b.replace(0, np.nan)
        elif f["op"] == "add":
            expected = a + b
        else:
            expected = a - b

        actual = processed[f["name"]]
        # 비유한값(inf/NaN) 유입 방지 및 부동소수점 오차 범위(rtol=1e-9, atol=1e-10) 내 일치 확인
        finite = np.isfinite(expected).all() and np.isfinite(actual).all()
        correct = bool(
            n > 0 and finite and np.allclose(actual, expected, rtol=1e-9, atol=1e-10)
        )
        rule("CON-001", f["name"] + "_formula", True, correct, correct)

    # 자동화로 검증 불가능한 외부 정확성·적시성은 미검증(not_verified)으로 명시 기록
    rule(
        "ACC-001", "external_accuracy", "독립 원천/측정 근거 확인", "not_verified", None
    )
    rule(
        "ACC-001",
        "source_version_timeliness",
        "업무 기준으로 갱신 시점 확인",
        "not_verified",
        None,
    )

    # 격리 행이 존재할 경우 원인 및 재사용 여부 수동 검토 항목 추가
    if len(rejected):
        rule(
            "REC-001",
            "quarantine_review",
            "격리 원인·사용 여부 검토",
            len(rejected),
            True,
            review=True,
        )

    status = decide(checks, bool(len(candidates) or len(rejected)))
    return {
        **ctx.evidence(),
        "status": status,
        "approved": False,
        "input_rows": len(raw),
        "input_columns": len(raw.columns),
        "cleaned_rows": len(clean),
        "rejected_rows": len(rejected),
        "processed_rows": n,
        "processed_columns": len(processed.columns),
        "duplicate_candidates": len(candidates),
        "duplicate_excess": int(clean.duplicated(subset=s["required"]).sum()),
        "raw_missing_cells": int(raw.isna().sum().sum()),
        "processed_required_missing_cells": int(
            processed[s["required"]].isna().sum().sum()
        ),
        "source_unchanged": source_ok,
        "checks": checks,
        "notes": "독립 정확성·적시성은 미검증. 승인 전 실제 학습/적재 보류.",
    }


def save_report(result, out):
    """
    종합 품질 리포트 JSON과 규칙별 검증 내역 CSV 파일 저장
    """
    write_json(out / "quality_report.json", result)
    save_csv(pd.DataFrame(result["checks"]), out / "validation_results.csv")


def main():
    """
    7교시 실행 진입점: 이전 단계 산출물 로드, 품질 대조, 결과 저장 및 실패 시 비정상 종료
    """
    begin_stage(7)
    ctx = get_context()
    clean = load_stage(ctx, 4, "cleaned.csv")
    rejected = load_stage(ctx, 4, "rejected_rows.csv")
    candidates = load_stage(ctx, 4, "duplicate_candidates.csv")
    processed = load_stage(ctx, 6, "features.csv")
    result = assess(ctx, clean, rejected, candidates, processed)
    out = output(7)
    save_report(result, out)
    record_stage(ctx, out, ["quality_report.json", "validation_results.csv"])
    print(result["status"], result["processed_rows"], result["processed_columns"])
    # 자동 검증 실패 시 후속 파이프라인 진행을 막기 위한 exit code 1 반환
    if result["status"] == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""
설계 평가
- 행 수 등식·원천 SHA-256·sample_id 집합 완전성·정제값 보존·수식 재계산까지 다층 정합성 검증 체계 구축
- 자동화 불가 영역(외부 정확성·적시성)을 임의 통과 처리하지 않고 미검증(not_verified)으로 분리 기록
- 검증 실패 시 Exit Code 1을 반환하여 불량 데이터의 후속 모델링·적재 유입 원천 차단
"""
