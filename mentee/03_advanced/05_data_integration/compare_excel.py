# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 부동소수점 미세 오차를 허용해 수치 동등성을 판별하기 위한 라이브러리
# - np : 허용 오차(atol=1e-12) 기반 행렬 비교(allclose)에 활용
import numpy as np

# 비교 대상 열·매핑·원천 경로·산출물 저장 및 무결성 해시 유틸리티
# - MEAS : 비교 대상 측정값 4개 열 목록
# - SPECIES : CSV target 정수 코드를 문자열 품종명으로 변환하는 매핑
# - output : 5교시 산출물 저장 디렉터리 경로 반환
# - write_json : 비교 결과를 JSON 파일로 기록
# - sha256 : 각 원천 파일의 무결성 해시 산출
# - IRIS : CSV 원천 파일 경로
# - XLSX : XLSX 원천 파일 경로
from common.config import IRIS, MEAS, SPECIES, XLSX, output, sha256, write_json

# 비교 대상 CSV·XLSX 원천 데이터 로더
# - load_iris : CSV 원천 Iris DataFrame 적재
# - load_excel : XLSX 원천 Iris DataFrame 적재
from common.loaders import load_excel, load_iris

"""동일 관측값의 CSV·XLSX 표현 일치 여부를 검증해 중복 병합(concat)을 방지하는 모듈"""


def compare_excel(out):
    """Iris CSV와 XLSX의 크기·측정값·레이블 일치 여부를 대조하고 JSON 판정 리포트를 저장하는 함수"""
    iris, excel = load_iris(), load_excel()
    # 크기 불일치 시 배열 비교 오류를 막기 위해 shape 동등성을 먼저 확인
    same_shape = iris.shape == excel.shape
    # 파일 포맷 간 직렬화 미세 오차를 감안해 절대 오차 1e-12 범위 내 측정값 일치 판별
    same_values = same_shape and np.allclose(
        iris[MEAS].to_numpy(dtype=float),
        excel[MEAS].to_numpy(dtype=float),
        rtol=0,
        atol=1e-12,
    )
    # 정수 코드(target)를 품종명으로 변환한 뒤 XLSX의 문자열 레이블과 순서까지 대조
    same_labels = (
        same_shape and iris.target.map(SPECIES).tolist() == excel.species.tolist()
    )

    # 수치·레이블이 모두 동일하면 독립 관측으로 오인해 행 결합하지 않도록 명확한 판정 코드 기록
    result = {
        "csv_rows": len(iris),
        "xlsx_rows": len(excel),
        "same_measurements": bool(same_values),
        "same_labels": bool(same_labels),
        "csv_sha256": sha256(IRIS),
        "xlsx_sha256": sha256(XLSX),
        "decision": "same_observations_do_not_concat"
        if same_values and same_labels
        else "review_required",
    }
    write_json(out / "excel_comparison.json", result)
    print(result)
    return result


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    compare_excel(output(5))


"""형식 간 부동소수점 허용 오차 비교와 해시 증빙을 결합해 동일 데이터의 중복 적재를 예방하는 구조"""
