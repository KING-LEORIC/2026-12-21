# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 파생 연산 결과의 결측·무한대 포함 여부를 일괄 판별하기 위한 수치 라이브러리
# - np : 새 열 대입 전 유한 실수 검증(isfinite)에 활용
import numpy as np

# 실행 난이도 분기와 교시별 산출물 저장 유틸리티
# - LEVEL : 중급 이상 시연(Scaling·단위 변환·인코딩) 실행 여부 분기
# - output : 6교시 산출물 저장 디렉터리 경로 반환
# - save_csv : 파생 특성이 추가된 결과 CSV 저장
# - write_json : 공통 모듈 호환 참조
from common.config import LEVEL, output, save_csv, write_json

# 파이프라인 단계 전환·이전 단계 산출물 로드·이력 기록 함수
# - begin_stage : 6교시 실행 환경 초기화
# - get_context : 현재 프로젝트 스키마·증빙 정보 조회
# - load_stage : 5교시 merged.csv 산출물 적재
# - record_stage : 산출물 파일 목록과 실행 이력 등록
from common.context import begin_stage, get_context, load_stage, record_stage

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 파생 특성 산점도·히스토그램 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

# Wine 스케일링 비교 시연 함수
# - compare_scaling : 표준화·Min-Max 분포 비교 차트 생성
from compare_scaling import compare_scaling

"""전체 통계 fit 없이 행 단위 연산만으로 스키마 정의 파생 특성을 안전하게 생성하고 시각화하는 모듈"""


def make_features(merged, schema):
    """스키마의 features 명세를 순회하며 곱·나눗셈·덧셈·뺄셈 파생 열을 검증 후 추가하는 함수"""
    # 입력 결합본 변형 방지를 위해 독립 복사본에서 작업 수행
    df = merged.copy()
    for f in schema["features"]:
        a, b = df[f["left"]], df[f["right"]]
        if f["op"] == "mul":
            # 열 이름 하드코딩 없이 스키마가 지정한 두 열의 행별 곱 계산
            v = a * b
        elif f["op"] == "div":
            # 임의 대체 없이 분모 0 존재 시 즉시 중단해 무한대·왜곡 전파 차단
            if b.eq(0).any():
                raise ValueError("분모가 0인 파생 특성")
            v = a / b
        elif f["op"] == "add":
            v = a + b
        else:
            v = a - b

        # 결측이나 양·음의 무한대가 섞인 파생 열 저장을 막기 위한 최종 유한값 가드
        if not np.isfinite(v).all():
            raise ValueError("파생 변수 유한값 위반")
        df[f["name"]] = v
    return df


def feature_plot(df, schema, out):
    """생성된 앞 두 개 파생 특성의 클래스별 산점도와 첫 특성 히스토그램을 저장하는 함수"""
    fields = [f["name"] for f in schema["features"]]
    # 비교할 파생 열이 2개 미만이거나 빈 입력일 경우 오류 없이 시각화 생략
    if len(fields) < 2 or df.empty:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.9))
    group = schema.get("lookup_field")
    # 그룹 열이 존재하면 클래스별 색상 분리로 파생 특성의 구분력 직관 확인
    if group and group in df:
        for name, part in df.groupby(group):
            ax1.scatter(part[fields[0]], part[fields[1]], s=22, alpha=0.7, label=name)
        ax1.legend(fontsize=9)
    else:
        ax1.scatter(df[fields[0]], df[fields[1]], s=22, alpha=0.7)
    ax1.set(title="Derived features", xlabel=fields[0], ylabel=fields[1])
    ax2.hist(df[fields[0]], bins=12, edgecolor="black", linewidth=0.5)
    ax2.set(title="Feature distribution", xlabel=fields[0], ylabel="Count")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.22)
    save_figure(fig, out / "figures/feature_distribution.png")


def main():
    """5교시 결합본에 파생 특성을 추가하고 시각화 및 난이도별 변환 시연을 실행하는 진입 함수"""
    begin_stage(6)
    ctx = get_context()
    merged = load_stage(ctx, 5, "merged.csv")
    df = make_features(merged, ctx.schema)
    out = output(6)
    save_csv(df, out / "features.csv")
    feature_plot(df, ctx.schema, out)

    # 시연 산출물이 실제 파생 결과와 혼동되지 않도록 demonstration 하위 폴더로 격리 저장
    if LEVEL >= 2:
        compare_scaling(out / "demonstration")
        # 단위 변환·인코딩 시연 함수 지연 임포트
        # - compare_transformations : cm→mm 변환과 원핫 인코딩 시연 CSV 저장
        from compare_scaling import compare_transformations

        compare_transformations(out / "demonstration")

    record_stage(ctx, out, ["features.csv"])
    print("파생 결과:", df.shape)


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    main()


"""데이터 누수 없는 행 단위 연산·이중 안전 가드(0 나눗셈/유한값)·시연 경로 격리를 결합한 견고한 파생 특성 구조"""
