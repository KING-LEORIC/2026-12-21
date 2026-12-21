# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 공통 데이터 타입 호환 참조용 라이브러리
# - pd : pandas 기반 Series·DataFrame 처리 환경 정렬
import pandas as pd

# 행 단위 완전성·유효값·허용 레이블 검사 공통 함수
# - row_checks : 변환된 DataFrame과 세 가지 규칙별 통과 여부 마스크 반환
from common.validation import row_checks

"""원천 데이터에서 규칙 위반 행을 삭제하지 않고 사유 코드와 함께 격리 분리해 건수 보존을 보장하는 모듈"""


def clean_rows(raw, schema):
    """스키마 검증을 통과한 정상 행과 위반 사유가 기록된 격리 행을 sample_id 부여 후 분리 반환하는 함수"""
    # 공통 검증 규칙으로 완전성·수치 유효성·허용 레이블 마스크를 일괄 산출
    x, complete, valid_value, valid_target = row_checks(raw, schema)

    # 세 가지 검증 조건을 모두 충족한 행만 정상 통과 대상으로 확정
    good = complete & valid_value & valid_target

    # 통과 행은 정규화 값 기준으로 독립 복사하고 원본 위치 추적을 위한 1기반 sample_id 부여
    valid = x.loc[good].copy()
    valid.insert(0, "sample_id", valid.index + 1)

    # 위반 행은 원본 값을 그대로 보존해 원인 조사가 가능하도록 raw에서 분리 복사 후 동일 sample_id 부여
    rejected = raw.loc[~good].copy()
    rejected.insert(0, "sample_id", rejected.index + 1)

    # 격리된 각 행이 위반한 모든 규칙 ID를 정해진 순서로 누적 기록
    reasons = []
    for i in rejected.index:
        # 한 행이 복수 규칙을 위반해도 누락 없이 확인할 수 있도록 개별 조건을 순차 점검
        violations = []
        if not complete[i]:
            violations.append("COM-001")
        if not valid_value[i]:
            violations.append("VAL-001")
        if not valid_target[i]:
            violations.append("VAL-002")
        # 후속 파싱 및 보고서 표기 일관성을 위해 세미콜론 구분자로 직렬화
        reasons.append(";".join(violations))

    rejected["reject_reason"] = reasons

    # 분리 과정에서 행 유실이나 중복이 발생했을 경우 조용히 넘어가지 않도록 즉시 차단
    if len(raw) != len(valid) + len(rejected):
        raise ValueError("건수 보존 위반")

    return valid, rejected


"""삭제 대신 원천 값 보존 격리·다중 사유 코드 부여·건수 보존 가드를 결합해 감사 추적성을 확보한 구조"""
