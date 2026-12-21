# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 중첩 JSON 객체를 점(.) 구분 표 형식으로 평탄화하기 위한 데이터 처리 라이브러리
# - pd : Feature 목록의 단일 레벨 테이블 변환(json_normalize)에 활용
import pandas as pd

# 교시별 산출물 경로 조회와 CSV 저장 유틸리티
# - output : 5교시 산출물 저장 디렉터리 경로 반환
# - save_csv : 추출된 속성 테이블 CSV 저장
from common.config import output, save_csv

# 원천 GeoJSON 파일 로더
# - load_geo : FeatureCollection 딕셔너리 적재
from common.loaders import load_geo

"""GeoJSON FeatureCollection의 중첩 속성을 좌표 분해 없이 행 단위 테이블로 평탄화하는 모듈"""


def flatten_geo(out):
    """GeoJSON features를 점 구분 컬럼으로 펼친 뒤 식별자·명칭·기하 유형만 선별해 CSV로 저장하는 함수"""
    g = load_geo()
    # 비정상 구조의 GeoJSON이 들어올 때 후속 키 참조 오류를 막기 위한 타입 가드
    if g.get("type") != "FeatureCollection":
        raise ValueError("FeatureCollection 필요")

    # 각 Feature를 1행으로 유지하고 좌표 배열은 explode하지 않도록 json_normalize로 속성만 평탄화
    flat = pd.json_normalize(g["features"])
    # 원본 DataFrame 변형 방지를 위해 필요한 핵심 3개 열만 독립 복사본으로 추출
    result = flat[["id", "properties.name", "geometry.type"]].copy()
    save_csv(result, out / "cities.csv")
    print("GeoJSON 행 수:", len(result))
    return result


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    flatten_geo(output(5))


"""입력 스키마 가드와 좌표 비분해 평탄화를 결합해 GeoJSON 핵심 속성을 간결하고 안전하게 표로 전환하는 구조"""
