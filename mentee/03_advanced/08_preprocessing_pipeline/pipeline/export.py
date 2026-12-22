# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 공통 저장 및 해시 무결성 모듈
# - save_csv : 최종 가공 테이블(processed.csv) 저장
# - sha256 : 산출물 및 원천 파일 무결성 지문 계산
# - write_json : 실행 매니페스트 JSON 직렬화 저장
from common.config import save_csv, sha256, write_json

# 공통 시각화 유틸리티 모듈
# - plt : Raw vs Processed 행·열 수 비교 막대 그래프 생성
# - save_figure : 비교 그래프 PNG 저장
from common.plotting import plt, save_figure

# 산출물 매니페스트 표준 파일명 상수
MANIFEST = "preprocessing_manifest.json"

"""
파이프라인 Export 단계 모듈
- 전처리 전후 행·열 비교 시각화 생성
- 원천 해시 최종 재확인 후 processed.csv 저장 및 전체 산출물 SHA-256 수집
- 임시 파일(.manifest.tmp) 교체 방식으로 손상 없는 매니페스트 기록 보장
"""


def draw_comparison(result, out):
    """
    실제 실행 결과 수치 기반으로 Raw/Processed 행·열 수 비교 그래프 저장
    """
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.3))
    for ax, values, title in [
        (axes[0], [result["input_rows"], result["processed_rows"]], "Row count"),
        (
            axes[1],
            [result["input_columns"], result["processed_columns"]],
            "Column count",
        ),
    ]:
        bars = ax.bar(["Raw", "Processed"], values)
        ax.bar_label(bars, padding=3)
        ax.set(title=title, ylim=(0, max(max(values) * 1.2, 1)))
        ax.grid(axis="y", alpha=0.25)
    save_figure(fig, out / "figures/preprocessing_comparison.png")


def collect_files(out):
    """
    실행 폴더 하위 모든 일반 파일의 상대 경로(POSIX 슬래시)와 SHA-256 해시 매핑 반환
    """
    # 매니페스트 자체의 해시는 자기참조 순환이 생기므로 목록에서 제외
    return {
        p.relative_to(out).as_posix(): sha256(p)
        for p in sorted(out.rglob("*"))
        if p.is_file() and p != out / MANIFEST
    }


def export_processed(ctx, result, processed, out):
    """
    비교 그래프 저장·원천 변경 재검증 후 processed.csv 내보내기 및 파일 해시 사전 반환
    """
    draw_comparison(result, out)
    # 내보내기 직전 원천 파일이 변경되지 않았는지 최종 확인
    if sha256(ctx.source) != ctx.source_hash:
        raise ValueError("원천 변경: 내보내기 중단")
    save_csv(processed, out / "processed.csv")
    return collect_files(out)


def save_manifest(out, manifest):
    """
    임시 파일에 기록 후 atomic replace로 preprocessing_manifest.json 안전 저장
    """
    temp_path = out / ".manifest.tmp"
    try:
        write_json(temp_path, manifest)
        temp_path.replace(out / MANIFEST)
    except OSError as err:
        # 매니페스트 기록 실패 시 미검증 가공본이 남지 않도록 즉시 제거
        (out / "processed.csv").unlink(missing_ok=True)
        raise OSError(
            f"실행 기록 저장 실패 — {manifest.get('error', '저장 경로와 권한 확인')}"
        ) from err


"""
설계 평가
- atomic replace로 중간 크래시 시 깨진 매니페스트 파일 잔존 방지
- 내보내기 직전 원천 해시 재확인으로 실행 도중 데이터 변조까지 탐지
"""
