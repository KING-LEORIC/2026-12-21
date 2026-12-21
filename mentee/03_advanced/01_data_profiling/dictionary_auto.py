# 상위 패키지 모듈을 런타임에 참조할 수 있도록 파이썬 탐색 경로 제어
import sys

# 실행 파일 위치 기준의 프로젝트 루트 경로 계산을 위한 경로 유틸리티
# - Path : OS 독립적인 상위 디렉터리 탐색 및 파일 경로 조합
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# openpyxl 스타일 객체의 공유 참조로 인한 부작용 방지
# - copy : 기존 템플릿 셀의 글꼴·채우기 서식을 독립 객체로 복제
from copy import copy

# 프로젝트 전역 경로 기준과 출력용 경로 변환 함수 참조
# - ROOT : 원본 Excel 템플릿 위치를 가리키는 기준 디렉터리
# - logical_path : 절대 경로 대신 표시용 논리 경로로 정규화
from common.config import ROOT, logical_path

# 기존 Excel 양식을 읽고 새 시트를 구성해 사본으로 저장하기 위한 라이브러리
# - load_workbook : 수동 작성본을 훼손하지 않기 위한 기존 워크북 로드
from openpyxl import load_workbook

"""원본 Excel 데이터 사전 양식에 DataFrame 메타정보를 자동 추출 시트로 추가해 새 사본으로 저장하는 모듈"""


def export_auto(df, info, path):
    """DataFrame의 열별 자료형·결측 수를 별도 시트에 기록하고 출처 메타정보와 함께 사본으로 저장하는 함수"""
    # 직접 작성본을 덮어쓰지 않고 사본 작업용으로 기존 템플릿 워크북 로드
    wb = load_workbook(ROOT / "reports/data_dictionary.xlsx")
    # 기존 헤더 셀 서식을 재사용하기 위해 첫 번째 시트 참조
    ws = wb.worksheets[0]

    # 재실행 시 기존 자동 추출 결과와의 중복·충돌 방지를 위한 시트 초기화
    if "자동 추출" in wb.sheetnames:
        del wb["자동 추출"]
    # 기존 작성 시트의 병합 셀 및 하단 설명 영역 훼손 방지를 위해 전용 시트 생성
    auto = wb.create_sheet("자동 추출")
    auto.append(["필드명", "현재 dtype", "결측 수"])

    # 모든 컬럼의 메타정보를 일관된 문자열·정수 타입으로 직렬화해 행 단위로 누적
    for c in df.columns:
        auto.append([str(c), str(df[c].dtype), int(df[c].isna().sum())])

    # 원본 스타일 객체의 직접 공유를 막고 헤더 시각 일관성 유지를 위해 서식 복제
    for cell in auto[1]:
        cell.font = copy(ws["A8"].font)
        cell.fill = copy(ws["A8"].fill)

    # 긴 필드명과 자료형 문자열의 잘림 방지 및 가독성 확보를 위한 열 너비 지정
    auto.column_dimensions["A"].width = 36
    auto.column_dimensions["B"].width = 20
    auto.column_dimensions["C"].width = 14
    # 스크롤 시 컬럼 제목 행을 고정해 다수 필드 비교 편의성 확보
    auto.freeze_panes = "A2"

    # 자동 생성 범위와 담당자 수동 검토 영역을 구분하고 데이터 출처·무결성 해시 기록
    auto["E1"] = (
        "자동 추출 정보만 참고. 작성 양식의 의미/단위/제약은 담당자가 검토합니다."
    )
    auto["E2"] = info["source"]
    auto["E3"] = info["source_sha256"]

    # 대상 출력 폴더 미존재 시 저장 실패 방지를 위한 상위 디렉터리 생성
    path.parent.mkdir(parents=True, exist_ok=True)
    # 원본 템플릿이 아닌 전달받은 사본 경로에만 결과 저장
    wb.save(path)
    print("자동 정보 사본:", logical_path(path))


"""수동 작성 양식을 보존한 채 전용 시트에 메타정보·서식·출처 해시를 분리 기록해 안전성과 재현성을 확보한 구조"""
