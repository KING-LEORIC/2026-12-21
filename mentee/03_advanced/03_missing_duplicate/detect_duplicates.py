# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""식별자 열을 제외한 원천 열 기준으로 동일값 중복 후보 행 전체를 원본 손상 없이 추출하는 모듈"""


def duplicates(df, columns):
    """지정된 원천 열(columns)만 비교해 중복 묶음에 속한 모든 후보 행의 독립 복사본을 반환하는 함수"""
    # sample_id 등 인공 식별자 때문에 동일값이 누락되지 않도록 비교 범위를 원천 열로 한정하고 첫 행까지 모두 표시
    mask = df.duplicated(subset=columns, keep=False)
    # 원본 DataFrame 변형 및 SettingWithCopyWarning 방지를 위해 필터링 결과의 독립 복사본 반환
    return df.loc[mask].copy()


"""비교 대상 열 명시·첫 행 포함 마스킹·복사본 반환으로 중복 후보를 안전하게 식별하는 간결한 구조"""
