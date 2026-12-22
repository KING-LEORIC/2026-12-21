# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산 및 디렉터리 순회용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 가공본 크기 대조용 데이터 처리 라이브러리
import pandas as pd

# 공통 경로·JSON 로드·해시 유틸리티 모듈
# - output : 단계별 기본 산출물 디렉터리 반환
# - read_json : 매니페스트 및 품질 보고서 로드
# - sha256 : 실제 파일 무결성 지문 재계산
from common.config import output, read_json, sha256

# 산출물 매니페스트 표준 파일명 상수 참조
from .export import MANIFEST

"""
파이프라인 산출물 검증 모듈
- 실행 기록을 맹신하지 않고 실제 폴더 파일 목록과 SHA-256 해시를 전수 대조
- 완료 상태·승인 상태·필수 파일 존재 여부·품질 보고서 일치 여부 일괄 검증
"""


def inventory(folder):
    """
    실행 폴더 내부의 모든 일반 파일 상대 경로 집합 반환(외부 심볼릭 링크 차단)
    """
    names = set()
    for path in folder.rglob("*"):
        if path.is_file() and path != folder / MANIFEST:
            # 폴더 탈출 경로 참조 방지
            if not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError("실행 폴더 외부에 있는 파일은 검증할 수 없습니다.")
            names.add(path.relative_to(folder).as_posix())
    return names


def verify_files(folder, files):
    """
    매니페스트 files 기록과 실제 디렉터리 목록·해시 지문 일치 여부 검증
    """
    actual = inventory(folder)
    if not isinstance(files, dict) or actual != set(files):
        raise ValueError(
            "기록과 실제 파일 목록이 다릅니다. 하위 폴더와 기록 파일 제외 여부를 확인하세요."
        )
    for name in sorted(actual):
        if sha256(folder / name) != files[name]:
            raise ValueError(f"파일 무결성 검사 실패 — {name}")


def verify(folder, *, evidence_only=False, require_comparison=False):
    """
    실행 폴더의 무결성·완료 상태·품질 리포트 일관성을 검증하고 매니페스트 반환
    """
    folder = Path(folder)
    if not (folder / MANIFEST).is_file():
        raise ValueError("실행 기록이 없습니다. 파이프라인을 먼저 실행하세요.")
    m = read_json(folder / MANIFEST)
    verify_files(folder, m["files"])

    # 실패 실행은 가공본 미존재·전달 차단 상태인지 검증하고 evidence_only일 때만 허용
    if m.get("status") == "failed":
        if (
            (folder / "processed.csv").exists()
            or m.get("approved") is not False
            or m.get("delivery") != "blocked"
        ):
            raise ValueError(
                "실패한 실행에서 가공본 또는 전달 가능 상태를 발견했습니다."
            )
        if not evidence_only:
            raise ValueError(
                f"전처리 실패 · {m.get('stage')} 단계 · {m.get('error', '실행 기록 확인')}"
            )
        return m

    if (
        m.get("status") not in {"pass", "review_required"}
        or m.get("stage") != "completed"
    ):
        raise ValueError("전처리가 완료되지 않았습니다.")
    if m.get("approved") is not False or m.get("delivery") != "review_only":
        raise ValueError("검토용 결과의 승인 상태를 확인하세요.")

    comparison = m.get("previous_stage_comparison")
    if comparison not in {"pass", "not_requested"} or (
        require_comparison and comparison != "pass"
    ):
        raise ValueError(
            "이전 단계 비교 결과가 없습니다. --compare-previous로 재실행하세요."
        )

    required = {
        "processed.csv",
        "merged.csv",
        "merge_report.json",
        "cleaned.csv",
        "rejected_rows.csv",
        "duplicate_candidates.csv",
        "quality_report.json",
        "validation_results.csv",
        "figures/preprocessing_comparison.png",
    }
    missing = required - set(m["files"])
    if missing:
        raise ValueError(f"필수 산출물 누락 — {sorted(missing)}")

    df = pd.read_csv(folder / "processed.csv")
    if df.empty or df.shape != (m["processed_rows"], m["processed_columns"]):
        raise ValueError("실행 기록과 가공본의 크기가 다릅니다.")
    if len(df) + m["rejected_rows"] != m["input_rows"]:
        raise ValueError("입력 행 수와 가공·격리 행 수 합이 다릅니다.")

    q = read_json(folder / "quality_report.json")
    for key in (
        "status",
        "approved",
        "input_rows",
        "processed_rows",
        "processed_columns",
        "rejected_rows",
        "duplicate_candidates",
    ):
        if q[key] != m[key]:
            raise ValueError(f"품질 보고서와 실행 기록이 다릅니다 — {key}")
    if any(test.get("status") == "failed" for test in q["checks"]):
        raise ValueError("필수 검사 실패가 남아 있습니다. 품질 판정을 확인하세요.")
    return m


def latest():
    """
    8교시 출력 폴더 내 가장 최근 수정된 preprocess_* 실행 디렉터리 반환
    """
    runs = [d for d in output(8).glob("preprocess_*") if d.is_dir()]
    if not runs:
        raise FileNotFoundError("먼저 파이프라인을 실행하세요.")
    return max(runs, key=lambda d: d.stat().st_mtime_ns)


"""
설계 평가
- 실제 파일 재해싱과 교차 문서(manifest ↔ quality_report) 대조로 위변조·부분 성공 차단
- 실패 증빙 검증(--evidence-only)과 정상 완료 검증을 명확히 분리 지원
"""
