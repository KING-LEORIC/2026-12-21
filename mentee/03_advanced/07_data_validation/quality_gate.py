# 실행 경로 설정 및 상위 패키지 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산 및 상위 디렉터리 탐색용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""
품질 게이트 판정 모듈
- 규칙별 검사 결과 목록과 수동 검토 플래그를 기반으로 최종 상태(failed/review_required/pass) 결정
- 기술적 실행 성공과 업무적 최종 승인의 혼동 방지
"""


def decide(checks, review_required):
    """
    검사 항목 중 실패가 있으면 즉시 failed 반환, 없을 때만 검토 필요 여부 및 pass 판정
    """
    # 검토 대상이 함께 존재하더라도 치명적 실패가 우선 차단되도록 최상단 검사
    if any(c["status"] == "failed" for c in checks):
        return "failed"

    # 외부 검토 플래그가 켜져 있거나 미검증·검토 필요 항목이 남아 있으면 보류 상태 반환
    if review_required or any(
        c["status"] in {"review_required", "not_checked"} for c in checks
    ):
        return "review_required"

    return "pass"


"""
설계 평가
- failed > review_required > pass 우선순위를 조기 반환(early return)으로 명확히 강제
- not_checked 항목을 통과로 간주하지 않는 보수적(fail-safe) 품질 게이트 구조
"""
