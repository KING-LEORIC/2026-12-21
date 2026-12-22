# 파이프라인 통합 실행 진입점 모듈
# - run : load부터 export까지 전처리 전체 단계 실행 및 매니페스트 반환
from .runner import run

# 산출물 무결성·완료 상태 검증 모듈
# - latest : 가장 최근 실행 결과 디렉터리 탐색
# - verify : 해시·필수 파일·품질 보고서 정합성 검증
from .verify import latest, verify

"""
독립 전처리 파이프라인 패키지 진입점
- 외부 호출자가 내부 모듈 구조를 알지 않고도 실행·검증 API에 직접 접근하도록 공개 심볼 재노출
"""

# 패키지 공개 인터페이스 명시적 제한
__all__ = ["latest", "run", "verify"]

"""
설계 평가
- 내부 단계 모듈(load/clean/map/feature/validate/export)을 은닉해 결합도 완화
- runner와 verify의 핵심 API만 재노출해 외부 import 경로 단순화
"""
