# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 공통 저장 유틸리티 모듈
# - save_csv : 정제·격리·중복 후보 테이블 CSV 저장
from common.config import save_csv

# 공통 행 단위 유효성 검증 모듈
# - row_checks : 필수 열 결측·수치 유효성·레이블 유효성 불리언 마스크 반환
from common.validation import row_checks

"""
파이프라인 Clean 단계 모듈
- 원천 행에 고유 sample_id를 부여해 이후 단계에서 누락·중복 추적 가능하도록 보장
- 결측·비유효 행은 임의 삭제 대신 rejected_rows.csv로 격리
- 측정값 동일 후보 행은 자동 제거하지 않고 review 대상으로 분리 기록
"""


def _build_reason(missing_mask, invalid_value_mask, invalid_label_mask):
    """
    행별 위반 규칙 코드를 세미콜론(;)으로 연결한 격리 사유 문자열 생성
    """
    reasons = []
    # 복합 오류를 한 번에 확인할 수 있도록 모든 위반 코드를 누적 기록
    if missing_mask:
        reasons.append("COM-001")
    if invalid_value_mask:
        reasons.append("VAL-001")
    if invalid_label_mask:
        reasons.append("VAL-002")
    return ";".join(reasons)


def clean_project(ctx, out):
    """
    원천 데이터를 검증·격리하고 중복 후보를 탐지해 파일 저장 후 (clean, rejected, candidates) 반환
    """
    schema = ctx.schema
    raw = ctx.raw.copy()
    # 원천 1-based 행 번호를 추적용 식별자로 고정 부여
    raw.insert(0, "sample_id", range(1, len(raw) + 1))

    # 필수 열 기준 결측·수치·레이블 유효성 마스크 산출
    _, complete, valid_value, valid_label = row_checks(raw[schema["required"]], schema)
    valid_mask = complete & valid_value & valid_label

    clean = raw.loc[valid_mask].copy().reset_index(drop=True)
    rejected = raw.loc[~valid_mask].copy().reset_index(drop=True)

    # 격리 행이 존재할 때만 위반 Rule ID 사유 열 추가
    if not rejected.empty:
        inv_pos = (~valid_mask).to_numpy().nonzero()[0]
        rejected["reject_reason"] = [
            _build_reason(
                not bool(complete.iloc[i]),
                not bool(valid_value.iloc[i]),
                not bool(valid_label.iloc[i]),
            )
            for i in inv_pos
        ]
    else:
        rejected["reject_reason"] = []

    # 측정값 전체가 같은 모든 행(keep=False)을 검토 대상 후보로 보존
    dup_mask = clean.duplicated(subset=schema["required"], keep=False)
    candidates = clean.loc[dup_mask].copy().reset_index(drop=True)

    save_csv(clean, out / "cleaned.csv")
    save_csv(rejected, out / "rejected_rows.csv")
    save_csv(candidates, out / "duplicate_candidates.csv")
    return clean, rejected, candidates


"""
설계 평가
- 데이터 손실 없이 정상(clean)·격리(rejected)·검토(candidates) 3분할 유지
- sample_id 기반 추적성과 위반 Rule ID 기록으로 후속 품질 대조(REC-001) 지원
"""
