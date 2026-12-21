# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 행 인덱스 기준 불리언 마스크 생성과 허용값 멤버십 검사를 위한 라이브러리
# - pd : target 제한 미설정 시 동일 인덱스의 True Series 생성에 활용
import pandas as pd

# 교시별 산출물 경로 조회와 검증 결과(JSON·CSV) 저장 유틸리티
# - output : 2교시 산출물 저장 디렉터리 경로 반환
# - save_csv : 규칙 위반 행 원본을 CSV로 저장
# - write_json : 검증 요약 지표를 JSON으로 기록
from common.config import output, save_csv, write_json

# 프로젝트 기본 데이터·스키마·증빙 메타정보를 일괄 제공하는 컨텍스트 로더
# - get_context : 원본 DataFrame, 스키마 명세, 원천 증빙 정보 조회
from common.context import get_context

# 행 단위 완전성·값 유효성 검사 공통 함수
# - row_checks : 변환된 DataFrame과 COM-001·VAL-001 통과 여부 마스크 반환
from common.validation import row_checks

"""원본 데이터를 스키마 명세와 대조해 필수 열·허용 레이블·규칙별 위반 건수를 검증하고 리포트를 저장하는 모듈"""


def validate(raw, schema):
    """스키마 구조·완전성·유효값·허용 레이블 검증을 수행해 요약 지표 사전과 위반 행 원본을 반환하는 함수"""
    # 열 이름·개수·순서가 다르거나 빈 입력일 경우 잘못된 후속 검사를 방지하기 위한 조기 차단
    if list(raw.columns) != schema["required"] or raw.empty:
        raise ValueError("Schema 불일치 또는 빈 입력")

    # 공통 규칙으로 완전성(complete)과 수치 유효성(valid_value) 판별 마스크 산출
    x, complete, valid_value, _ = row_checks(raw, schema)

    # 스키마에 허용 레이블 목록이 정의된 경우에만 제한 검사 수행
    allowed = schema.get("allowed_target")
    if allowed is None:
        # 제한 조건 부재 시 인덱스 정합성을 유지한 채 모든 행을 정상 처리
        label_ok = pd.Series(True, index=x.index)
    else:
        # 지정된 label 열 값이 허용 집합에 포함되는지 행 단위로 판별
        label_ok = x[schema["label"]].isin(allowed)

    # 세 가지 검증 규칙을 모두 통과한 행만 최종 유효 행으로 확정
    valid = complete & valid_value & label_ok

    # 한 행이 복수 규칙을 위반해도 각 규칙별 결함 규모를 정확히 파악하도록 독립 집계
    rules = {
        "COM-001": int((~complete).sum()),
        "VAL-001": int((~valid_value).sum()),
        "VAL-002": int((~label_ok).sum()),
    }

    # 직렬화 일관성을 위한 기본 int 변환 결과와 추후 추적용 위반 행 원본 복사본 반환
    return {
        "rows": len(raw),
        "valid": int(valid.sum()),
        "invalid": int((~valid).sum()),
        "violations_by_rule": rules,
    }, raw.loc[~valid].copy()


def main():
    """기본 컨텍스트 데이터에 스키마 검증을 실행하고 요약 JSON·위반 행 CSV를 저장하는 진입 함수"""
    ctx = get_context()
    result, invalid = validate(ctx.raw, ctx.schema)
    out = output(2)
    # 검증 결과에 원천 파일 경로·해시 등 증빙 메타정보를 병합해 재현성 확보
    write_json(out / "schema_validation.json", {**ctx.evidence(), **result})
    save_csv(invalid, out / "invalid_rows.csv")
    print(result)


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    main()


"""스키마 구조 사전 가드와 행 단위 불리언 마스크 조합으로 다중 규칙 위반을 누락 없이 집계·추적하는 구조"""
