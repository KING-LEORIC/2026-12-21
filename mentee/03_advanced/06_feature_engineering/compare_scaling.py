# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 시연 대상 Wine 원천 데이터 로더
# - load_wine : Scaling 비교 대상 magnesium 수치열 추출
from common.loaders import load_wine

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 원본·표준화·Min-Max 분포 히스토그램 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

"""Wine magnesium의 표준화·Min-Max 스케일링과 Iris 단위 변환·원핫 인코딩을 시연하는 모듈"""


def compare_scaling(out):
    """원본·표준화(Z-score)·Min-Max 분포를 나란히 비교한 히스토그램을 저장하는 함수"""
    s = load_wine()["magnesium"]
    # 상수 열에서의 0 나눗셈으로 인한 NaN·무한대 생성 방지
    if s.std(ddof=0) == 0 or s.max() == s.min():
        raise ValueError("상수 열: Scaling 분모가 0")

    # 원본을 보존한 채 평균 0·모집단 표준편차 1 기준 표준화 값 산출
    z = (s - s.mean()) / s.std(ddof=0)
    # 0~1 범위로 선형 축소한 Min-Max 결과를 병행 계산해 두 스케일링 방식 대조
    mm = (s - s.min()) / (s.max() - s.min())

    # 세 분포의 빈도 높이를 동일 y축에서 직관적으로 비교하기 위한 1×3 공유 축 구성
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), sharey=True)
    for ax, v, name in zip(
        axes, [s, z, mm], ["Original", "Standardization", "Min-Max"]
    ):
        ax.hist(v, bins=12, edgecolor="black", linewidth=0.5)
        ax.set(title=name, xlabel="Magnesium" if name == "Original" else "Scaled value")
        ax.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Count")
    # 실제 모델 개발 시 데이터 누수 방지를 위해 Train에만 fit해야 함을 명시
    fig.suptitle("Demonstration only - fit on Train in model development")
    save_figure(fig, out / "figures/scaling_comparison.png")


def compare_transformations(out):
    """Iris의 cm→mm 단위 변환과 품종 원핫 인코딩 시연 사본을 CSV로 저장하는 함수"""
    # 시연 전용 함수 호출 시에만 pandas·설정·로더를 지연 임포트해 기본 의존성 부담 축소
    # - pd : 품종 문자열의 원핫 인코딩(get_dummies) 및 열 결합에 활용
    import pandas as pd

    # 품종 매핑과 시연 CSV 저장 유틸리티
    # - SPECIES : target 정수 코드를 품종명으로 매핑
    # - save_csv : 단위 변환·인코딩 시연 파일 기록
    from common.config import SPECIES, save_csv

    # 시연용 Iris 원천 데이터 로더
    # - load_iris : 원본 측정값 및 target 열 적재
    from common.loaders import load_iris

    iris = load_iris()
    # 원천 단위(cm) 보존과 변환값(mm) 검증 편의성을 위해 원본 열과 나란히 저장
    units = iris[["sepal_length_cm", "petal_length_cm"]].copy()
    units["sepal_length_mm"] = units["sepal_length_cm"] * 10
    units["petal_length_mm"] = units["petal_length_cm"] * 10
    save_csv(units, out / "unit_conversion_demo.csv")

    # 라벨 표현 설명 전용 시연본으로 본 모델 입력(X)과 분리 보관
    species = iris["target"].map(SPECIES).rename("species")
    encoded = pd.get_dummies(species, prefix="species", dtype=int)
    save_csv(pd.concat([species, encoded], axis=1), out / "label_encoding_demo.csv")


"""상수 열 분모 가드·지연 임포트·시연 안내 명시를 통해 데이터 누수 오해와 불필요한 의존성을 줄인 구조"""
