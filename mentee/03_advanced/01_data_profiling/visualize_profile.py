# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 프로젝트 루트 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 실행 파일 위치 기반 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 무한대·NaN 값을 필터링해 그래프 축 범위 깨짐을 방지하기 위한 수치 라이브러리
# - np : 유한 실수 판별(isfinite)에 활용
import numpy as np

# 문자열 혼재 열을 수치형으로 안전 변환하고 결측을 제거하기 위한 데이터 처리 라이브러리
# - pd : errors="coerce" 기반 수치 변환에 활용
import pandas as pd

# 프로젝트 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 히스토그램·상자 그림·막대 그래프 렌더링
# - save_figure : 일관된 저장 옵션으로 PNG 산출물 기록
from common.plotting import plt, save_figure

"""수치형 열의 분포(히스토그램·상자 그림)와 선택적 클래스 분포 막대 그래프를 PNG로 저장하는 시각화 모듈"""


def draw_profile(df, column, folder, label=None):
    """유한 수치만 선별해 분포 복합 차트를 생성하고 레이블 열 지정 시 클래스 빈도 차트를 추가 저장하는 함수"""
    # 비수치 문자열 혼재 시 예외 중단 없이 결측 처리 후 제외
    s = pd.to_numeric(df[column], errors="coerce").dropna()
    # inf/-inf 포함 시 히스토그램 구간 계산과 x축 범위가 왜곡되는 현상 방지
    s = s[np.isfinite(s)]
    # 유효 수치가 없을 때 빈 플롯 생성 및 오류 발생을 막기 위한 조기 반환
    if s.empty:
        print("그래프 생략: 유한 수치 없음", column)
        return

    # 동일 가로축에서 분포 밀도와 이상치를 직관적으로 대조하기 위한 상하 2단(3:1) 공유 축 구성
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(8.8, 4.4), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )
    # 12개 구간의 빈도 분포를 명확히 구분하기 위해 얇은 테두리를 적용한 히스토그램 렌더링
    ax1.hist(s, bins=12, edgecolor="black", linewidth=0.5)
    ax1.set(title=f"Distribution - {column}", ylabel="Count")
    ax1.grid(axis="y", alpha=0.25)

    # 사분위수와 IQR 1.5배 기준 이상치를 가로 방향으로 정렬해 위쪽 히스토그램과 범위 비교
    ax2.boxplot(s, vert=False, whis=1.5)
    # 의미 없는 단일 y축 눈금 제거로 시각 잡음 최소화
    ax2.set_yticks([])
    ax2.set(xlabel=column)
    ax2.grid(axis="x", alpha=0.25)
    save_figure(fig, folder / "distribution.png")

    # 레이블 열이 실제 DataFrame에 존재할 때만 클래스 불균형 점검용 막대 그래프 추가 생성
    if label and label in df:
        # 누락된 클래스까지 놓치지 않기 위해 결측 포함 집계
        counts = df[label].value_counts(dropna=False)
        fig, ax = plt.subplots(figsize=(7, 3.3))
        # 숫자형 클래스 ID도 범주형 축으로 균등 배치하기 위해 문자열로 변환
        bars = ax.bar(counts.index.astype(str), counts.values)
        # 정확한 빈도를 즉시 판독할 수 있도록 막대 상단 여백에 수치 라벨 표시
        ax.bar_label(bars, padding=3)
        # 상단 라벨이 그래프 테두리에 잘리지 않도록 최대 빈도 대비 20% 여유 높이 확보
        ax.set(
            title="Class distribution",
            xlabel="Class ID",
            ylabel="Count",
            ylim=(0, max(counts) * 1.2),
        )
        ax.grid(axis="y", alpha=0.25)
        save_figure(fig, folder / "class_distribution.png")


"""유한 수치 검증 가드와 공유 x축 복합 플롯을 결합해 데이터 분포와 이상치를 안정적으로 시각화하는 구조"""
