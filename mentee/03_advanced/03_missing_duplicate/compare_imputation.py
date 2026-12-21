# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 교육용 결측값 주입과 동일 구간 히스토그램 경계 계산을 위한 수치 라이브러리
# - np : 결측 마스킹(nan) 및 고정 bin 경계 산출에 활용
import numpy as np

# 비교 요약표 생성과 가상 시계열 보간 테스트를 위한 데이터 처리 라이브러리
# - pd : DataFrame 요약 및 ffill·interpolate 연산에 활용
import pandas as pd

# 결측 처리 비교 결과 CSV 저장 유틸리티
# - save_csv : 처리 방식별 요약 지표를 파일로 기록
from common.config import save_csv

# 실습용 Wine 원천 데이터 로더
# - load_wine : 결측 시뮬레이션 대상 magnesium 열 추출
from common.loaders import load_wine

# 공통 스타일이 적용된 Matplotlib 핸들 및 PNG 저장 유틸리티
# - plt : 비교 히스토그램 및 시계열 보간 그래프 렌더링
# - save_figure : 일관된 옵션으로 시각화 산출물 저장
from common.plotting import plt, save_figure

"""교육용 사본에 단일 결측을 주입해 유지·삭제·평균·중앙값 대체 및 가상 시계열 보간 결과를 비교 시각화하는 모듈"""


def compare_imputation(out):
    """Wine magnesium 샘플의 결측 처리 방식별 분포·통계를 비교하고 가상 시계열 보간 차트를 저장하는 함수"""
    # 원본 데이터셋 오염을 막기 위해 앞 12행만 독립 사본으로 분리
    original = load_wine()["magnesium"].iloc[:12].copy()
    # 원천 품질과 혼동되지 않도록 교육용 사본의 3번째 값만 의도적으로 결측 처리
    missing = original.copy()
    missing.iloc[2] = np.nan

    # 원본과 missing 사본을 훼손하지 않으면서 관측값 평균으로 결측 셀만 보정
    mean_filled = missing.fillna(missing.mean())
    # 네 가지 결측 대응 전략을 동일 조건으로 대조하기 위한 비교 사전 구성
    variants = {
        "retain": missing,
        "drop": missing.dropna(),
        "mean": mean_filled,
        "median": missing.fillna(missing.median()),
    }

    # 처리 방식별 막대 위치·너비 왜곡을 막기 위해 원본 기준 8개 구간 경계 고정
    bins = np.histogram_bin_edges(original, bins=8)
    # 5개 분포를 동일 축 범위에서 한눈에 대조하기 위한 2×3 공유 축 서브플롯 구성
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.4), sharex=True, sharey=True)
    for ax, (name, values) in zip(
        axes.flat, {"original": original, **variants}.items()
    ):
        ax.hist(values.dropna(), bins=bins, edgecolor="black", linewidth=0.5)
        ax.set_title(f"{name} (n={values.count()})")
        ax.set_xlabel("Magnesium")
        ax.grid(axis="y", alpha=0.25)
    # 미사용 6번째 빈 칸의 축·테두리를 숨겨 시각 잡음 제거
    axes.flat[-1].axis("off")
    # 실제 원천 결함이 아닌 실습용 마스킹 사본임을 제목에 명시해 오해 방지
    fig.suptitle("Teaching copy - one value masked (not source quality)")
    save_figure(fig, out / "figures/missing_comparison.png")

    # 각 전략의 행 수·관측 수·평균 변화를 정량 비교할 수 있도록 기본 타입으로 변환해 저장
    save_csv(
        pd.DataFrame(
            [
                {
                    "method": name,
                    "rows": len(v),
                    "observed": int(v.count()),
                    "mean": float(v.mean()),
                }
                for name, v in variants.items()
            ]
        ),
        out / "imputation_comparison.csv",
    )

    # 비시계열 Wine 행 순서에 보간을 오적용하지 않도록 별도 시간순 가상 시리즈로 개념 예시 구성
    s = pd.Series([20.0, np.nan, 26.0], index=[9, 10, 11])
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    ax.plot(s.index, s, "o-", label="Observed")
    ax.plot(s.index, s.ffill(), "o--", label="Forward fill")
    ax.plot(s.index, s.interpolate(), "s--", label="Linear interpolation")
    ax.set(
        title="Illustrative time series (not Wine)",
        xlabel="Hour",
        ylabel="Value",
        xticks=[9, 10, 11],
    )
    ax.legend()
    ax.grid(alpha=0.25)
    save_figure(fig, out / "figures/timeseries_missing.png")


"""원본 사본 보존·고정 히스토그램 경계·시계열 가상 예시 분리를 통해 결측 대체 효과를 왜곡 없이 대조하는 구조"""
