# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 입력 유한성 검증과 수치 조건 판별을 위한 라이브러리
# - np : IQR·표준편차 계산 전 inf/NaN 사전 차단(isfinite)에 활용
import numpy as np

# 전 열 IQR 스캔 결과 요약표 생성을 위한 데이터 처리 라이브러리
# - pd : 스캔 레코드 리스트의 DataFrame 변환에 활용
import pandas as pd

# 주 프로젝트 데이터 정제 실행 모듈
# - clean_project : Wine 보조 탐색과 분리된 주 데이터 정제 파이프라인 수행
from clean_data import clean_project

# 실행 수준·원천 경로·산출물 저장 및 무결성 해시 유틸리티
# - LEVEL : 난이도 단계에 따른 전 열 스캔 실행 여부 분기
# - WINE : 해시 계산용 Wine 원천 파일 경로
# - output : 4교시 산출물 저장 디렉터리 경로 반환
# - save_csv : 이상치 후보 및 전 열 스캔 표 저장
# - sha256 : 보조 분석 출처 무결성 해시 산출
# - write_json : 이상치 탐색 요약 메타정보 저장
from common.config import LEVEL, WINE, output, save_csv, sha256, write_json

# 파이프라인 단계 전환·컨텍스트 조회·이력 기록 함수
# - begin_stage : 4교시 단계 실행 환경 초기화
# - get_context : 주 프로젝트 원천·스키마·증빙 정보 조회
# - record_stage : 산출물 파일 목록과 실행 이력 등록
from common.context import begin_stage, get_context, record_stage

# 보조 이상치 탐색 대상 Wine 데이터 로더
# - load_wine : magnesium 및 전체 수치 열 탐색용 DataFrame 적재
from common.loaders import load_wine

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : IQR 상자 그림·산점도·Z-score 분포 그래프 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

# 이상치 처리 정책 비교 모듈
# - compare_cleaning : 유지·삭제·Clipping 비교 차트 및 요약표 생성
from compare_cleaning import compare_cleaning

"""Wine 데이터에 IQR·Z-score 이상치 후보 탐색 및 처리 정책 비교를 수행하고 주 프로젝트 정제를 함께 실행하는 모듈"""


def iqr_candidates(s, k=1.5):
    """IQR 울타리 경계(lower, upper)와 경계 밖 이상치 후보 불리언 마스크를 반환하는 함수"""
    # 비유한 값·빈 입력·음수 계수로 인한 경계 왜곡을 방지하기 위한 사전 가드
    if s.empty or not np.isfinite(s).all() or not np.isfinite(k) or k < 0:
        raise ValueError("IQR 입력/계수 확인")

    # 누적 비율 25%·75% 지점으로 하위·상위 사분위수 산출
    q1, q3 = s.quantile([0.25, 0.75])
    # 중앙 50% 구간의 퍼짐 정도(음수 불가) 계산
    iqr = q3 - q1
    lower, upper = q1 - k * iqr, q3 + k * iqr
    # 경계와 동일한 값은 정상으로 간주하고 엄격히 벗어난 값만 검토 후보로 표시
    mask = (s < lower) | (s > upper)
    return lower, upper, mask


def z_candidates(s, k=3.0):
    """모집단 표준편차 기준 Z-score 시리즈와 |z| > k 후보 마스크를 반환하는 함수"""
    std = s.std(ddof=0)
    # 상수 열(std==0)이나 비유한 표준편차에서의 0 나눗셈·무한대 발생 차단
    if s.empty or not np.isfinite(std) or std == 0:
        raise ValueError("Z-score 계산 불가: 표준편차 0 또는 유효하지 않음")

    # 방향성 판독이 가능하도록 절댓값 변환 전 부호를 유지한 표준화 점수 산출
    z = (s - s.mean()) / std
    return z, z.abs() > k


def wine_analysis(out):
    """Wine magnesium 열의 IQR·Z-score 이상치 후보 탐색, 시각화, 처리 정책 비교를 실행하는 함수"""
    df = load_wine()
    s = df["magnesium"]
    lower, upper, mask = iqr_candidates(s)

    # 검토 시 원천 행 위치를 바로 역추적할 수 있도록 source_index와 규칙 ID·경계 기록
    cand = df.loc[mask].copy()
    cand.insert(0, "source_index", cand.index)
    cand["rule_id"], cand["lower"], cand["upper"] = "OUT-001", lower, upper
    save_csv(cand, out / "outlier_candidates.csv")
    write_json(
        out / "outlier_summary.json",
        {
            "source": "Wine magnesium",
            "source_sha256": sha256(WINE),
            "k": 1.5,
            "lower": float(lower),
            "upper": float(upper),
            "candidates": int(mask.sum()),
            "values": sorted(cand.magnesium.tolist()),
            "policy": "review",
        },
    )

    # 상자 그림 요약과 개별 인덱스별 후보 위치를 나란히 배치해 분포와 위치 정보를 동시에 판독
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(10.2, 3.9), gridspec_kw={"width_ratios": [1, 2.4]}
    )
    ax1.boxplot(s, whis=1.5)
    ax1.set(
        title="Box Plot (k=1.5)", ylabel="Magnesium", xticks=[1], xticklabels=["Wine"]
    )
    ax2.scatter(s.index[~mask], s[~mask], s=14, alpha=0.7, label="In fence")
    ax2.scatter(s.index[mask], s[mask], s=22, color="C1", label="Candidate")
    for ax in (ax1, ax2):
        ax.axhline(lower, linestyle="--", color="C3")
        ax.axhline(upper, linestyle="--", color="C3")
        ax.grid(axis="y", alpha=0.25)
    ax2.set(title=f"{mask.sum()} candidates / {len(s)} rows", xlabel="Source index")
    ax2.legend(fontsize=9)
    save_figure(fig, out / "figures/iqr_boxplot.png")

    # IQR 결과를 보완하는 정규성 기반 이상치 후보를 히스토그램·산점도로 병행 시각화
    z, zmask = z_candidates(s)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.7))
    a.hist(z, bins=12, edgecolor="black", linewidth=0.5)
    a.set(title="Z-score distribution", xlabel="Z-score", ylabel="Count")
    b.scatter(z.index[~zmask], z[~zmask], s=14, label="In range")
    b.scatter(z.index[zmask], z[zmask], s=22, color="C1", label="Candidate")
    for k in [-3, 3]:
        a.axvline(k, linestyle="--", color="C3")
        b.axhline(k, linestyle="--", color="C3")
    b.set(
        title=f"{zmask.sum()} candidates (|z| > 3)",
        xlabel="Source index",
        ylabel="Z-score",
    )
    b.legend(fontsize=9)
    save_figure(fig, out / "figures/zscore.png")

    compare_cleaning(s, lower, upper, out)
    return df


def scan_columns(df):
    """target 열을 제외한 모든 수치형 열에 IQR 후보 탐색을 수행해 요약 표를 반환하는 함수"""
    records = []
    # 범주형 레이블(target)을 수치 이상치로 오탐하지 않도록 제외하고 전 수치 열 순회
    for c in df.select_dtypes(include="number").columns.drop("target", errors="ignore"):
        lo, hi, mask = iqr_candidates(df[c])
        records.append(
            {
                "column": c,
                "lower": float(lo),
                "upper": float(hi),
                "candidates": int(mask.sum()),
            }
        )
    return pd.DataFrame(records)


def main():
    """Wine 보조 이상치 탐색과 주 프로젝트 데이터 정제를 별도 폴더에 격리 실행하는 진입 함수"""
    begin_stage(4)
    out = output(4)
    # 보조 데이터 분석 산출물이 주 프로젝트 정제 파일과 섞이지 않도록 wine 하위 경로로 분리
    wine = wine_analysis(out / "wine")
    # 중급 이상 난이도에서만 전체 수치 열 IQR 스캔 표를 추가 생성
    if LEVEL >= 2:
        save_csv(scan_columns(wine), out / "wine/all_columns_iqr.csv")

    ctx = get_context()
    clean_project(ctx, out)
    record_stage(
        ctx,
        out,
        [
            "cleaned.csv",
            "rejected_rows.csv",
            "duplicate_candidates.csv",
            "cleaning_summary.json",
        ],
    )
    print("Wine 후보와 주 데이터 정제 결과를 별도 폴더에 저장했습니다.")


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    main()


"""엄격한 사전 입력 가드·이중 탐지(IQR/Z-score)·보조 분석 경로 격리를 결합해 오탐과 산출물 혼재를 방지하는 구조"""
