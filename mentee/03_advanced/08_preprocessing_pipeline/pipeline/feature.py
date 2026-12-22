# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 0 나눗셈 방지 및 유한성 검사용 수치 연산 라이브러리
import numpy as np

# 공통 시각화 유틸리티 모듈
# - plt : 산점도·히스토그램 생성용 matplotlib 인터페이스
# - save_figure : 분포 시각화 PNG 파일 저장
from common.plotting import plt, save_figure

"""
파이프라인 Feature 단계 모듈
- 스키마에 정의된 행 단위 사칙연산 파생 특성을 계산(데이터 누수 없음)
- 0 나눗셈·비유한값(inf/NaN) 유입 차단 및 파생 특성 분포 시각화 저장
"""


def make_features(merged, schema):
    """
    결합된 테이블에 schema['features'] 파생 열을 추가한 독립 DataFrame 반환
    """
    df = merged.copy()
    for f in schema.get("features", []):
        left = df[f["left"]]
        right = df[f["right"]]
        op = f["op"]

        # 지원 연산자별 계산 수행 및 나눗셈 0 분모 명시적 차단
        if op == "mul":
            values = left * right
        elif op == "div":
            values = left / right.replace(0, np.nan)
        elif op == "add":
            values = left + right
        elif op == "sub":
            values = left - right
        else:
            raise ValueError(f"지원하지 않는 파생 연산자 — {op}")

        # 비유한값 발생 시 다운스트림 모델 학습 오류를 막기 위해 즉시 중단
        if not np.isfinite(values).all():
            raise ValueError(f"파생 특성 비유한값 발생 — {f['name']}")
        df[f["name"]] = values
    return df


def feature_plot(processed, schema, out):
    """
    생성된 파생 특성 산점도 및 첫 번째 파생 특성 히스토그램을 figures/에 저장
    """
    feats = [f["name"] for f in schema.get("features", [])]
    if not feats:
        return

    group_col = schema.get("lookup_field") or schema.get("label")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4))

    # 파생 특성이 2개 이상이면 클래스별 산점도로 분리도 확인
    if len(feats) >= 2 and group_col and group_col in processed.columns:
        for name, grp in processed.groupby(group_col):
            axes[0].scatter(grp[feats[0]], grp[feats[1]], alpha=0.75, label=str(name))
        axes[0].set(title="Derived features", xlabel=feats[0], ylabel=feats[1])
        axes[0].legend()
    else:
        axes[0].hist(processed[feats[0]], bins=15, edgecolor="black")
        axes[0].set(title=feats[0], xlabel=feats[0], ylabel="Count")
    axes[0].grid(alpha=0.25)

    axes[1].hist(processed[feats[0]], bins=12, edgecolor="black")
    axes[1].set(title="Feature distribution", xlabel=feats[0], ylabel="Count")
    axes[1].grid(axis="y", alpha=0.25)
    save_figure(fig, out / "figures/feature_distribution.png")


"""
설계 평가
- 전체 통계량이 아닌 행 단위 연산만 수행해 Train/Test 누수 가능성 차단
- 연산 결과의 np.isfinite() 검증으로 결측·무한대 전파 조기 방지
"""
