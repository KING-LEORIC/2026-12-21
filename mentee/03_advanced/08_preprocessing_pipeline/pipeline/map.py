# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 테이블 결합·그룹 집계용 데이터 처리 라이브러리
import pandas as pd

# 공통 저장 유틸리티 모듈
# - save_csv : 집계 요약 테이블 CSV 저장
from common.config import save_csv

# 공통 시각화 유틸리티 모듈
# - plt : 클래스별 평균 막대 그래프 생성용 matplotlib 인터페이스
# - save_figure : 그래프 이미지 파일 저장
from common.plotting import plt, save_figure

"""
파이프라인 Map 단계 모듈
- 스키마에 정의된 lookup 테이블로 N:1 left join 수행 및 매핑 누락 건수 기록
- 레이블별 주요 수치 열 평균을 집계해 class_summary.csv 및 막대 그래프 저장
"""


def merge_labels(clean, schema):
    """
    정제본과 lookup 테이블을 다대일 검증 모드로 결합하고 (merged, merge_report) 반환
    """
    # lookup 정의가 없는 데이터셋은 결합을 건너뛰고 비적용 상태 반환
    if not schema.get("lookup"):
        return clean.copy(), {
            "input": len(clean),
            "output": len(clean),
            "matched": None,
            "unmatched": None,
            "status": "not_applicable",
        }

    label = schema["label"]
    field = schema["lookup_field"]
    lookup = pd.DataFrame(
        [(r["key"], r["name"]) for r in schema["lookup"]], columns=[label, field]
    )

    # 오른쪽 키 중복으로 행이 팽창하는 오류를 차단하기 위해 many_to_one 검증 활성화
    merged = clean.merge(
        lookup, on=label, how="left", validate="many_to_one", indicator=True
    )
    matched = int(merged["_merge"].eq("both").sum())
    unmatched = int(merged["_merge"].eq("left_only").sum())
    # 검증 후 내부 결합 표시 열 제거로 다운스트림 스키마 오염 방지
    merged = merged.drop(columns=["_merge"])

    report = {
        "input": len(clean),
        "output": len(merged),
        "matched": matched,
        "unmatched": unmatched,
        "status": "pass" if unmatched == 0 and len(merged) == len(clean) else "failed",
    }
    return merged, report


def aggregate(merged, schema, out):
    """
    레이블 기준 수치 열 평균 집계표 및 대표 특성 막대 그래프 생성·저장
    """
    group_col = schema.get("lookup_field") or schema.get("label")
    numeric_cols = schema.get("numeric", [])
    if not group_col or group_col not in merged.columns or not numeric_cols:
        return None

    summary = merged.groupby(group_col, dropna=False)[numeric_cols].mean().reset_index()
    save_csv(summary, out / "class_summary.csv")

    # 대표 비교 열이 존재할 때만 시각화 생성
    target_col = (
        "petal_length_cm" if "petal_length_cm" in numeric_cols else numeric_cols[0]
    )
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    bars = ax.bar(summary[group_col].astype(str), summary[target_col])
    ax.bar_label(bars, fmt="%.3f", padding=3)
    ax.set(title=f"{target_col} - Mean by class", ylabel=target_col)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, out / "figures/class_summary.png")
    return summary


"""
설계 평가
- many_to_one 검증과 indicator로 조인 팽창·매핑 누락을 동시에 탐지
- lookup 미정의 데이터셋에서도 안전하게 not_applicable 처리하는 범용 구조
"""
