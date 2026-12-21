"""Dry Bean 원본 데이터의 완전 중복 후보 마스크와 초과 중복 행 수를 산출하는 모듈"""


def mark_duplicates(frame):
    """원본을 변경하지 않고 동일 행 묶음 전체 마스크와 첫 행 제외 초과 건수를 반환하는 함수"""
    # 동일 묶음의 첫 행까지 모두 표시해 검토 대상 전체를 누락 없이 식별하기 위한 불리언 마스크 생성
    mask = frame.duplicated(keep=False)
    # 각 묶음에서 첫 행만 유지할 때의 초과 건수를 기본 int로 집계해 직렬화 일관성 확보
    extra = int(frame.duplicated(keep="first").sum())
    # 원본 삭제·정렬 없이 중복 후보 표시와 초과 건수 요약을 정해진 순서로 반환
    return mask, extra


"""원본 불변성을 유지한 채 duplicated의 keep 옵션 분리만으로 중복 후보와 초과분을 간결하게 판별하는 구조"""
