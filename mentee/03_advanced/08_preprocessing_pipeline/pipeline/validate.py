# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 파생 특성 유한성·근사 일치 검증용 수치 연산 라이브러리
import numpy as np

# DataFrame 정밀 비교 및 검증 결과 CSV 변환용 라이브러리
import pandas as pd

# 공통 저장 및 해시 무결성 모듈
# - save_csv : 규칙별 검사 내역 CSV 저장
# - sha256 : 원천 파일 변경 여부 확인용 해시 계산
# - write_json : 종합 품질 보고서 JSON 저장
from common.config import save_csv, sha256, write_json

# 공통 행 단위 유효성 검사 모듈
# - row_checks : 필수 열 결측·수치·레이블 유효성 마스크 반환
from common.validation import row_checks

"""
파이프라인 Validate 단계 모듈
- 품질관리 계획서 Rule ID(COM/VAL/UNI/CON/REC/ACC)와 실행 결과 일괄 대조
- 행 수 등식·원천 SHA-256·sample_id 집합 완전성·수식 정합성 다층 검증
- failed > review_required > pass 우선순위의 보수적 품질 게이트 판정
"""


def decide(checks, review_required):
    """
    실패 항목 존재 시 즉시 failed 반환, 없을 때만 검토 필요·미검증 여부 및 pass 판정
    """
    # 검토 대상과 실패 항목이 공존해도 치명적 실패를 최우선으로 차단
    if any(c["status"] == "failed" for c in checks):
        return "failed"
    # 미검증(not_checked)을 자동 통과로 간주하지 않는 fail-safe 기준 적용
    if review_required or any(
        c["status"] in {"review_required", "not_checked"} for c in checks
    ):
        return "review_required"
    return "pass"


def assess(ctx, clean, rejected, candidates, processed):
    """
    전체 단계 산출물에 대한 Rule ID별 품질 검사 수행 및 종합 리포트 딕셔너리 반환
    """
    s = ctx.schema
    raw = ctx.raw
    checks = []

    def rule(rule_id, metric, expected, actual, passed=None, review=False):
        """
        개별 검사 결과를 표준 스키마로 변환해 checks 목록에 누적 기록
        """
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

    _, complete, valid_value, valid_label = row_checks(processed[s["required"]], s)
    n = len(processed)
    # 0행 데이터가 전체 통과로 오판되지 않도록 n > 0 조건 병행 확인
    rule(
        "COM-001",
        "required_missing_rows",
        0,
        int((~complete).sum()),
        bool(n and complete.all()),
    )
    rule(
        "VAL-001",
        "valid_numeric_rows",
        n,
        int(valid_value.sum()),
        bool(n and valid_value.all()),
    )
    rule(
        "VAL-002",
        "valid_label_rows",
        n,
        int(valid_label.sum()),
        bool(n and valid_label.all()),
    )

    unique = bool(processed.sample_id.is_unique)
    rule("UNI-001", "sample_id_unique", True, unique, unique and n > 0)
    rule(
        "UNI-001",
        "same_value_candidates",
        "검토 대상",
        len(candidates),
        True,
        review=len(candidates) > 0,
    )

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

    counts_ok = len(raw) == len(clean) + len(rejected) and len(clean) == n and n > 0
    rule(
        "REC-001", "row_reconciliation", len(raw), len(clean) + len(rejected), counts_ok
    )
    source_ok = sha256(ctx.source) == ctx.source_hash
    rule("REC-001", "source_sha256_unchanged", True, source_ok, source_ok)

    # 행 수 일치만으로 놓칠 수 있는 ID 교체·누락 오류 방지용 집합 완전성 대조
    cids = set(clean.sample_id)
    rids = set(rejected.sample_id)
    pids = set(processed.sample_id)
    expected_ids = set(range(1, len(raw) + 1))
    ids_ok = (
        cids.isdisjoint(rids)
        and (cids | rids) == expected_ids
        and clean.sample_id.is_unique
        and rejected.sample_id.is_unique
        and cids == pids
    )
    rule("REC-001", "source_id_coverage", True, bool(ids_ok), bool(ids_ok))

    # 파생 특성 생성 중 정제 원천값이 변형되지 않았는지 허용오차 내 대조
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

    for f in s.get("features", []):
        a, b = processed[f["left"]], processed[f["right"]]
        if f["op"] == "mul":
            expected = a * b
        elif f["op"] == "div":
            expected = a / b.replace(0, np.nan)
        elif f["op"] == "add":
            expected = a + b
        else:
            expected = a - b

        actual = processed[f["name"]]
        finite = np.isfinite(expected).all() and np.isfinite(actual).all()
        correct = bool(
            n > 0 and finite and np.allclose(actual, expected, rtol=1e-9, atol=1e-10)
        )
        rule("CON-001", f["name"] + "_formula", True, correct, correct)

    # 자동화 불가 영역(외부 정확성·적시성)은 미검증으로 분리 기록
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
    종합 품질 보고서 JSON과 세부 검증 내역 CSV 파일 저장
    """
    write_json(out / "quality_report.json", result)
    save_csv(pd.DataFrame(result["checks"]), out / "validation_results.csv")


"""
설계 평가
- 정합성·유일성·보존성·수식 재계산을 모두 단일 모듈로 통합해 7교시 의존성 완전 제거
- 기술적 통과(pass)와 업무 승인(approved: false)을 분리해 오배포 리스크 최소화
"""
