# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산 및 03_advanced 루트 탐색용 클래스
from pathlib import Path

# 08_preprocessing_pipeline/pipeline 기준으로 2단계 상위(03_advanced)를 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 공통 실행 컨텍스트 조회 모듈
# - get_context : 원천 CSV·스키마·해시·규칙 버전을 묶은 컨텍스트 객체 생성
from common.context import get_context

"""
파이프라인 Load 단계 모듈
- 지정된 프로젝트 설정(또는 기본 Iris)에 대한 원천 데이터·스키마·해시 증거 로드
- 후속 단계가 동일한 컨텍스트 객체를 공유하도록 단일 진입점 제공
"""


def load_project(project=None):
    """
    프로젝트 경로를 받아 원천 데이터와 스키마가 담긴 컨텍스트 반환
    """
    # 프로젝트 미지정 시 common 기본 설정으로 자동 폴백
    return get_context(project)


"""
설계 평가
- 3~7교시 폴더 sys.path 연결 없이 common.context만 직접 참조하는 경량 구조
- 원천 경로와 SHA-256 해시 수집 책임을 load 단계로 한정해 추적성 확보
"""
