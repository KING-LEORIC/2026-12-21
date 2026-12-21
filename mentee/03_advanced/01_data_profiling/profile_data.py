# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 입력 파일 경로 정규화 및 프로젝트 루트 기준 경로 구성
from pathlib import Path

# 개별 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# CLI 옵션으로 데이터셋·외부 파일·시각화 열 등을 유연하게 전환하기 위한 파서
import argparse

# DataFrame 수치형 판별과 표 기반 통계 처리를 위한 핵심 라이브러리
# - pd : 시각화 대상 열 자동 선택 시 수치형 dtype 판별에 활용
import pandas as pd

# 데이터 원천 경로 상수 및 프로파일링 산출물 저장·무결성 해시 유틸리티
# - DRY_BEAN : Dry Bean 데이터셋 원천 경로
# - GEO : 지리 데이터셋 원천 경로(향후·공통 호환 참조)
# - ROOT : 프로젝트 기준 루트 경로
# - WINE : Wine 데이터셋 원천 경로
# - XLSX : Excel 데이터셋 원천 경로
# - logical_path : 절대 경로를 표시·기록용 논리 경로로 정규화
# - output : 교시별 산출물 저장 디렉터리 경로 반환
# - save_csv : 열별 통계 표를 CSV 파일로 저장
# - sha256 : 데이터 출처 식별 및 탐색 폴더명 충돌 방지를 위한 해시 계산
# - write_json : 요약 프로파일 메타정보를 JSON 파일로 저장
from common.config import (
    DRY_BEAN,
    GEO,
    ROOT,
    WINE,
    XLSX,
    logical_path,
    output,
    save_csv,
    sha256,
    write_json,
)

# 프로젝트 기본 데이터와 스키마 설정을 일괄 제공하는 컨텍스트 로더
# - get_context : 기본 원천 파일·원본 DataFrame·분석 열 설정 조회
from common.context import get_context

# 다양한 포맷의 원천 데이터를 DataFrame으로 적재하는 로더 함수 모음
# - load_dry_bean : Dry Bean 데이터셋 적재
# - load_excel : Excel 원천 데이터 적재
# - load_geo : 지리 데이터셋 적재
# - load_iris : Iris 데이터셋 적재
# - load_table : 사용자 지정 외부 CSV/XLSX/JSON 파일 적재
# - load_wine : Wine 데이터셋 적재
from common.loaders import (
    load_dry_bean,
    load_excel,
    load_geo,
    load_iris,
    load_table,
    load_wine,
)

# 선택된 수치형 열의 분포 시각화를 담당하는 로컬 모듈
# - draw_profile : 분석 열과 레이블 열 기준 프로파일 차트 생성
from visualize_profile import draw_profile

"""원천 데이터셋의 규모·결측·중복·기초 통계를 산출하고 리포트·차트·자동 사전을 생성하는 프로파일링 모듈"""


def profile(df):
    """DataFrame의 전체 요약 지표 사전과 열별 기초 통계표를 생성해 반환하는 함수"""
    # 하드코딩 없이 실제 데이터 크기를 기록하기 위해 shape 언패킹
    rows, columns = df.shape
    # 행·열 전체 셀의 결측 수를 단일 정수로 집계해 직렬화 일관성 확보
    missing = int(df.isna().sum().sum())
    # 중복 검토 대상을 빠짐없이 파악하기 위해 첫 행까지 포함한 전체 중복 묶음 행 수 계산
    candidates = int(df.duplicated(keep=False).sum())
    # 수치형과 범주·문자열 열을 누락 없이 비교하기 위해 모든 타입을 포함하고 행 기준으로 전치
    stats = df.describe(include="all").T

    # 전치 과정에서 열 누락이나 순서 왜곡이 발생했을 경우 잘못된 리포트 생성을 조기 차단
    if list(stats.index) != list(df.columns):
        raise ValueError("모든 자료형의 열이 원래 순서대로 통계표에 있는지 확인하세요.")

    # 통계표만으로 각 열의 자료형과 결측 규모를 함께 점검할 수 있도록 보조 지표 결합
    stats["dtype"] = df.dtypes.astype(str)
    stats["missing"] = df.isna().sum()
    # 결측을 고유값으로 오인하지 않도록 제외하고 열별 실제 다양성(카디널리티) 집계
    stats["unique"] = df.nunique(dropna=True)

    # 요약 지표와 열 이름이 일반 컬럼으로 복원된 통계표를 함께 반환해 JSON·CSV 저장에 최적화
    return {
        "rows": rows,
        "columns": columns,
        "missing": missing,
        "duplicate_candidates": candidates,
        "duplicate_excess": int(df.duplicated().sum()),
    }, stats.reset_index(names="column")


def main():
    """CLI 인자에 따라 데이터 원천을 선택해 프로파일링, 시각화, 자동 데이터 사전 생성을 실행하는 진입 함수"""
    # 프로젝트 기본 데이터와 외부 탐색 데이터를 단일 스크립트로 처리하기 위한 인자 정의
    p = argparse.ArgumentParser()
    p.add_argument(
        "--dataset", choices=["project", "wine", "dry_bean", "excel"], default="project"
    )
    p.add_argument(
        "--input", type=Path, help="선택: 일반 CSV/XLSX/객체 목록 JSON (탐색 전용)"
    )
    p.add_argument("--records-key", help="선택 JSON의 레코드 배열 Key")
    p.add_argument("--column", help="그릴 수치형 열 이름")
    p.add_argument(
        "--auto-dictionary",
        action="store_true",
        help="자동 추출 정보를 별도 Excel 사본으로 생성",
    )
    args = p.parse_args()
    ctx = get_context()

    # 외부 파일 지정 시 프로젝트 설정보다 우선 적용해 자유 탐색 지원
    if args.input:
        source = args.input.resolve()
        df = load_table(source, records_key=args.records_key)
    # 내장 보조 데이터셋 선택 시 매핑된 경로와 로더 함수로 일관 적재
    elif args.dataset != "project":
        source, fn = {
            "wine": (WINE, load_wine),
            "dry_bean": (DRY_BEAN, load_dry_bean),
            "excel": (XLSX, load_excel),
        }[args.dataset]
        df = fn()
    # 별도 지정이 없으면 프로젝트 기본 컨텍스트의 원천 데이터 사용
    else:
        source, df = ctx.source, ctx.raw

    # 빈 입력에서의 무의미한 통계 산출 및 후속 시각화 오류를 방지하기 위한 가드
    if df.empty:
        raise ValueError("빈 데이터: Profiling 불가")

    info, stats = profile(df)
    # 결과 추적성과 재현성 확보를 위해 원천 논리 경로 및 내용 기반 해시 첨부
    info.update(source=logical_path(source), source_sha256=sha256(source))
    # 보조·외부 탐색 결과가 기본 프로젝트 산출물을 덮어쓰지 않도록 해시 기반 경로로 격리
    out = (
        output(1)
        if not args.input and args.dataset == "project"
        else output(1) / "exploration" / f"{source.stem}_{sha256(source)[:8]}"
    )

    print(df.shape)
    df.info()
    print(stats.to_string(index=False))
    print(info)
    write_json(out / "data_profile.json", info)
    save_csv(stats, out / "profile_report.csv")

    # 명시 열이 없으면 기본 분석 열 또는 target을 제외한 첫 수치형 열을 자동 선택해 시각화 실패 최소화
    col = args.column or (
        ctx.schema["analysis_column"]
        if args.dataset == "project" and not args.input
        else next(
            (c for c in df if pd.api.types.is_numeric_dtype(df[c]) and c != "target"),
            None,
        )
    )
    # 수치형 열 부재 시 예외로 중단하지 않고 안내 메시지만 출력해 JSON/CSV 산출물 보존
    if col is None:
        print("수치형 열 없음: --column으로 의미 있는 수치 열을 지정하세요.")
    else:
        draw_profile(
            df,
            col,
            out / "figures",
            ctx.schema.get("label")
            if not args.input and args.dataset == "project"
            else ("target" if args.dataset == "wine" and not args.input else None),
        )

    # 옵션 활성 시에만 지연 임포트해 불필요한 openpyxl 의존성 로딩 방지
    if args.auto_dictionary:
        # 자동 데이터 사전 Excel 사본 생성 함수
        # - export_auto : 프로파일링 결과와 원천 정보를 별도 시트 사본으로 내보내기
        from dictionary_auto import export_auto

        export_auto(df, info, out / "data_dictionary_auto.xlsx")
    print("저장:", logical_path(out))


# 모듈 임포트 시 의도치 않은 CLI 실행을 막기 위한 진입점 보호
if __name__ == "__main__":
    main()


"""단일 프로파일링 엔진에 데이터셋 분기·해시 기반 산출물 격리·지연 임포트를 결합해 확장성과 재현성을 확보한 구조"""
