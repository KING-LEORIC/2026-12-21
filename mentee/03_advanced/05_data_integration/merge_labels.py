# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys

# OS 독립적 경로 계산과 실행 파일 기준 상위 디렉터리 탐색용 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 스키마 정의 lookup 목록을 결합용 기준 테이블로 변환하기 위한 라이브러리
# - pd : lookup DataFrame 생성 및 다대일 merge 검증에 활용
import pandas as pd

"""정제 데이터와 스키마 lookup 테이블을 N:1 왼쪽 결합하고 미매칭·행 수 보존을 엄격 검증하는 모듈"""


def merge_labels(clean, schema):
    """label 열 기준 다대일 결합을 수행해 검증된 결과 DataFrame과 결합 리포트 사전을 반환하는 함수"""
    # 매핑 규칙이 없는 데이터셋은 원본 복사본과 미적용 상태를 그대로 반환해 불필요한 실패 방지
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

    # 오른쪽 키 중복으로 인한 행 뻥튀기 차단(many_to_one)과 누락 키 식별(_merge)을 동시에 수행
    merged = clean.merge(
        lookup, on=label, how="left", validate="many_to_one", indicator=True
    )

    # _merge 열이 both가 아닌 모든 행(left_only 등)을 집계해 미매칭 규모를 정량화
    unmatched = int(merged["_merge"].ne("both").sum())

    # 결합 후 행 수가 변했거나 미매칭이 단 한 건이라도 존재하면 불완전 매핑 전파를 막기 위해 즉시 중단
    if len(merged) != len(clean) or unmatched:
        raise ValueError("결합 관계 또는 라벨 매핑 오류")

    # 검증 완료 후 내부 보조 열(_merge)을 제거한 깨끗한 테이블과 통과 리포트 반환
    return merged.drop(columns="_merge"), {
        "input": len(clean),
        "output": len(merged),
        "matched": len(merged) - unmatched,
        "unmatched": unmatched,
        "status": "pass",
    }


"""many_to_one 제약·indicator 미매칭 집계·행 수 보존 가드를 삼중 적용해 조용한 결합 오류를 원천 차단하는 구조"""
