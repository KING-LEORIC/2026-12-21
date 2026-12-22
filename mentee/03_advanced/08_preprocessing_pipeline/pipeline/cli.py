# CLI 인자 파싱용 표준 모듈
import argparse

# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 인자 타입 처리용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 출력 경로 표시용 공통 유틸리티 모듈
# - logical_path : 절대 경로를 작업 기준 논리 경로 문자열로 변환
from common.config import logical_path

# 통합 실행 및 산출물 검증 API 상대 import
from .runner import run
from .verify import latest, verify

"""
파이프라인 CLI 진입점 모듈
- python -m pipeline.cli run / verify 서브커맨드 제공
- 실행 실패 또는 검증 중단 시 Exit Code 1 반환으로 자동화 스크립트 연동 지원
"""


def _cmd_run(args):
    """
    run 서브커맨드 실행 및 상태·경로 출력
    """
    out, m = run(args.project, args.compare_previous)
    print("상태:", m["status"], "경로:", logical_path(out))
    if m["status"] == "failed":
        print("오류:", m.get("error"))
        raise SystemExit(1)
    print("검토용 데이터입니다. 승인 전 실제 학습/적재하지 않습니다.")


def _cmd_verify(args):
    """
    verify 서브커맨드 실행 및 무결성·완료 상태 출력
    """
    try:
        folder = args.folder or latest()
        print("검증 대상", folder.name)
        m = verify(
            folder,
            evidence_only=args.evidence_only,
            require_comparison=args.require_comparison,
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("검증 중단 —", exc)
        raise SystemExit(1)

    if m["status"] == "failed":
        print("실패 증빙의 무결성만 확인했습니다. 전처리 실패 —", m.get("error"))
    else:
        print(
            "검증 완료 ·",
            m["status"],
            "· 파일",
            len(m["files"]),
            "개 · 6교시 비교",
            m["previous_stage_comparison"],
        )
        print("승인 전 검토용 결과입니다.")


def main():
    """
    run·verify 서브커맨드 파서 구성 및 명령 디스패치
    """
    parser = argparse.ArgumentParser(description="독립 전처리 파이프라인 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="전처리 파이프라인 실행")
    p_run.add_argument("--project", type=Path)
    p_run.add_argument("--compare-previous", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_ver = sub.add_parser("verify", help="실행 산출물 무결성·상태 검증")
    p_ver.add_argument("folder", type=Path, nargs="?")
    choice = p_ver.add_mutually_exclusive_group()
    choice.add_argument("--evidence-only", action="store_true")
    choice.add_argument("--require-comparison", action="store_true")
    p_ver.set_defaults(func=_cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

"""
설계 평가
- 단일 진입점에서 run과 verify를 서브커맨드로 통합해 사용성 향상
- 비정상 상태에서 일관된 Exit Code 1 반환으로 CI·배치 스크립트 실패 감지 용이
"""
