# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 세 가지 처리 정책을 동일 구간으로 비교하기 위한 수치 라이브러리
# - np : 원본 기준 고정 히스토그램 구간 경계 산출에 활용
import numpy as np

# 정책별 통계 비교표를 생성·저장하기 위한 데이터 처리 라이브러리
# - pd : 비교 지표 리스트의 DataFrame 변환에 활용
import pandas as pd

# 정책 비교 요약표 CSV 저장 유틸리티
# - save_csv : 유지·삭제·Clipping 비교 지표 파일 기록
from common.config import save_csv

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 계단형 히스토그램·상자 그림 복합 차트 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

"""이상치 후보에 유지·삭제·Clipping 세 가지 정책을 적용해 분포·통계 변화를 비교 시각화하는 모듈"""


def compare_cleaning(s, lower, upper, out):
    """하한·상한 기준 유지·삭제·Clipping 결과를 동일 축에 시각화하고 정책별 요약 CSV를 저장하는 함수"""
    # 원본 시리즈 훼손 없이 범위 이탈 값만 경계값으로 치환한 독립 결과 생성
    clipped = s.clip(lower, upper)
    # 세 가지 처리 전략을 동일 조건으로 대조하기 위한 비교 사전 구성
    methods = {"retain": s.copy(), "drop": s[s.between(lower, upper)], "clip": clipped}

    # 정책별 막대 경계 흔들림 방지를 위해 원본 기준 12개 구간 고정
    bins = np.histogram_bin_edges(s, bins=12)
    # 상단 분포 밀도와 하단 사분위·이상치 변화를 동일 가로축에서 대조하기 위한 2단 공유 축 구성
    fig, axes = plt.subplots(
        2, 1, figsize=(9.4, 4.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
    )
    # 세 분포가 서로 가려지지 않도록 채우기 없는 계단형(step) 윤곽선으로 중첩 렌더링
    for name, v in methods.items():
        axes[0].hist(
            v, bins=bins, histtype="step", linewidth=1.5, label=f"{name} (n={len(v)})"
        )
    axes[0].legend()
    axes[0].set(ylabel="Count", title="Wine - policy comparison only")
    axes[1].boxplot(list(methods.values()), vert=False, whis=1.5)
    axes[1].set_yticks([1, 2, 3], labels=list(methods))
    axes[1].set(xlabel="Magnesium")
    save_figure(fig, out / "figures/cleaning_comparison.png")

    # 행 보존·값 변경 수·삭제 수·평균 변화를 정량 대조할 수 있도록 기본 타입으로 변환해 저장
    save_csv(
        pd.DataFrame(
            [
                {
                    "policy": k,
                    "rows": len(v),
                    "mean": float(v.mean()),
                    "changed_values": int((v != s.loc[v.index]).sum()),
                    "removed_rows": len(s) - len(v),
                }
                for k, v in methods.items()
            ]
        ),
        out / "policy_comparison.csv",
    )


"""원본 불변성 유지·고정 구간 계단형 히스토그램·정량 변경 지표 요약을 결합해 정책 간 트레이드오프를 명확히 드러내는 구조"""
