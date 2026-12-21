"""Dry Bean 원본 데이터의 규모, 결측 현황, 품종별 분포를 집계하는 모듈"""


def describe_beans(frame):
    """원본 데이터프레임의 행 수, 전체 결측 셀 수, 품종별 건수 사전을 반환하는 함수"""
    # 하드코딩 없이 실제 데이터 규모를 반영하기 위해 행 축의 길이 추출
    rows = frame.shape[0]
    # 두 축의 결측치를 일괄 합산하고 기본 int로 변환해 일관된 숫자 타입 보장
    missing = int(frame.isna().sum().sum())
    # 품종명을 키로 갖는 기본 dict로 변환해 후속 조회와 검증 편의성 확보
    counts = frame["Class"].value_counts().to_dict()
    # 규모, 결측 수, 품종별 분포를 정해진 순서의 튜플로 묶어 반환
    return rows, missing, counts


"""하드코딩을 배제하고 pandas 벡터화 연산으로 규모·결측·분포를 간결하게 집계하는 구조"""
