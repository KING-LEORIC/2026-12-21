# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 실행 난이도 분기와 교시별 산출물 저장 유틸리티
# - LEVEL : 중급 이상 보조 변환(Geo·Excel) 실행 여부 결정
# - output : 5교시 산출물 저장 디렉터리 경로 반환
# - save_csv : 결합본·집계 요약표 CSV 저장
# - write_json : 결합 리포트 JSON 기록
from common.config import LEVEL, output, save_csv, write_json

# 파이프라인 단계 전환·이전 단계 산출물 로드·이력 기록 함수
# - begin_stage : 5교시 실행 환경 초기화
# - get_context : 현재 프로젝트 데이터·스키마·증빙 정보 조회
# - load_stage : 4교시 cleaned.csv 산출물 적재
# - record_stage : 산출물 목록과 실행 이력 등록
from common.context import begin_stage, get_context, load_stage, record_stage

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 클래스별 평균 막대 그래프 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

# 레이블 코드와 명칭 lookup 테이블 결합 모듈
# - merge_labels : 정제본에 매핑 열 추가 및 결합 검증 리포트 반환
from merge_labels import merge_labels

"""4교시 정제본을 불러와 레이블을 결합하고 품종별(또는 전체) 기초 통계 집계 및 시각화를 수행하는 모듈"""


def aggregate(df, schema, out):
    """lookup 설정 여부에 따라 그룹별 건수·평균·최솟값·최댓값 집계표와 평균 막대 그래프를 저장하는 함수"""
    label = schema.get("label")
    field = schema["analysis_column"]

    # 분류 라벨이나 매핑 규칙이 없는 데이터셋은 그룹 집계 대신 전체 수치 요약으로 안전 대체
    if not label or not schema.get("lookup"):
        stats = (
            df[field].describe().rename("value").rename_axis("statistic").reset_index()
        )
        save_csv(stats, out / "numeric_summary.csv")
        return

    group = schema["lookup_field"]
    # 입력 순서를 유지하고 그룹 열을 일반 컬럼으로 보존해 CSV·그래프 후속 활용성 확보
    summary = (
        df.groupby(group, sort=False)[field]
        .agg(count="size", mean="mean", minimum="min", maximum="max")
        .reset_index()
    )

    # 후속 그래프·보고서와의 계약 불일치를 저장 전에 차단하기 위한 컬럼 스키마 검증
    if list(summary.columns) != [group, "count", "mean", "minimum", "maximum"]:
        raise ValueError(
            "20261221-A-05-04 · 그룹 열과 건수, 평균, 최솟값, 최댓값의 이름과 순서를 확인하세요."
        )
    # 그룹 집계 과정의 행 누락·중복 여부를 확인하기 위한 총 건수 보존 가드
    if int(summary["count"].sum()) != len(df):
        raise ValueError("20261221-A-05-04 · 그룹별 건수 합이 결합 행 수와 다릅니다.")

    save_csv(summary, out / "class_summary.csv")

    fig, ax = plt.subplots(figsize=(8.8, 3.4))
    bars = ax.bar(summary[group], summary["mean"])
    # 막대 높이를 소수점 셋째 자리까지 직접 표기해 그룹 간 차이 판독성 향상
    ax.bar_label(bars, fmt="%.3f", padding=3)
    ax.set(title=f"{field} - Mean by class", xlabel="Class", ylabel=field)
    ax.grid(axis="y", alpha=0.25)
    # 비음수 지표에서 상단 수치 라벨 잘림 방지를 위한 y축 여유 공간(20%) 확보
    if len(summary) and summary["mean"].min() >= 0:
        ax.set_ylim(0, max(float(summary["mean"].max()) * 1.2, 0.1))
    save_figure(fig, out / "figures/class_summary.png")


def main():
    """4교시 정제본을 로드해 레이블 결합·집계 및 난이도별 보조 데이터 변환을 실행하는 진입 함수"""
    begin_stage(5)
    ctx = get_context()
    clean = load_stage(ctx, 4, "cleaned.csv")
    # 빈 정제본으로 인한 무의미한 결합·집계 실행을 방지하기 위한 조기 가드
    if clean.empty:
        raise ValueError("정제 결과가 비어 있습니다. 4교시 격리 결과를 확인하세요.")

    merged, report = merge_labels(clean, ctx.schema)
    out = output(5)
    save_csv(merged, out / "merged.csv")
    write_json(out / "merge_report.json", {**ctx.evidence(), **report})
    aggregate(merged, ctx.schema, out)

    # 중급 이상에서만 필요한 지리·Excel 비교 모듈을 지연 임포트해 불필요한 의존성 로딩 방지
    if LEVEL >= 2:
        # GeoJSON 평탄화 보조 변환 함수
        # - flatten_geo : 중첩 지리 데이터를 표 형식으로 변환 저장
        from flatten_geo import flatten_geo

        flatten_geo(out)
        # Excel 비교 리포트 생성 함수
        # - compare_excel : 다중 시트/형식 비교 산출물 생성
        from compare_excel import compare_excel

        compare_excel(out)

    record_stage(ctx, out, ["merged.csv", "merge_report.json"])
    print(report)


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    main()


"""명시적 스키마·건수 보존 검증 가드와 조건부 지연 임포트를 결합해 결합·집계 단계의 신뢰성과 확장성을 확보한 구조"""
