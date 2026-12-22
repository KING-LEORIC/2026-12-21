# 실행 경로 설정 및 상위 패키지(common) 참조용 표준 모듈
import sys

# 격리된 실행 결과 디렉터리 생성용 표준 모듈
import tempfile

# UTC 타임스탬프 기록용 표준 모듈
# - UTC : 시간대 모호성 없는 표준 시각 기준
# - datetime : 실행 시작·종료 시각 생성 클래스
from datetime import UTC, datetime

# - Path : OS 독립적 경로 계산용 클래스
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 6교시 산출물과의 정합성 대조용 라이브러리
import pandas as pd

# 공통 경로·JSON 저장·해시 유틸리티 모듈
# - output : 8교시 기본 산출물 디렉터리 반환
# - save_csv : 중간 산출물(merged.csv) 저장
# - sha256 : 실패 증빙 파일 해시 계산
# - write_json : 매핑 리포트(merge_report.json) 저장
from common.config import output, save_csv, sha256, write_json

# 이전 단계 산출물 로드용 컨텍스트 유틸리티
# - load_stage : --compare-previous 옵션 시 6교시 features.csv 로드
from common.context import load_stage

# 각 전처리 단계 모듈 상대 import
from .clean import clean_project
from .export import collect_files, export_processed, save_manifest
from .feature import feature_plot, make_features
from .load import load_project
from .map import aggregate, merge_labels
from .validate import assess, save_report
from .verify import inventory, verify_files

"""
파이프라인 오케스트레이터 모듈
- load → clean → map → feature → validate → export 순서로 단계 실행
- 예외 발생 시 processed.csv 제거 및 실패 증빙 매니페스트 보존 보장
"""


def run(project=None, compare_previous=False, *, destination=None):
    """
    독립 전처리 파이프라인 전체 실행 후 (출력 경로, manifest 딕셔너리) 반환
    """
    out = Path(
        tempfile.mkdtemp(
            prefix="preprocess_",
            dir=destination if destination is not None else output(8),
        )
    )
    manifest = {
        "run_id": out.name,
        "started_at": datetime.now(UTC).isoformat(),
        "status": "running",
        "approved": False,
        "stage": "load",
        "files": {},
    }
    try:
        # 1. Load: 원천 데이터·스키마·해시 증거 확보
        ctx = load_project(project)
        manifest.update(ctx.evidence())

        # 2. Clean: 유효성 격리 및 중복 후보 탐지
        manifest["stage"] = "clean"
        clean, rejected, candidates = clean_project(ctx, out)
        if clean.empty:
            raise ValueError("정제 후 빈 데이터: 내보내기 중단")

        # 3. Map: N:1 레이블 결합 및 클래스별 요약 집계
        manifest["stage"] = "map"
        merged, merge_report = merge_labels(clean, ctx.schema)
        save_csv(merged, out / "merged.csv")
        write_json(out / "merge_report.json", merge_report)
        aggregate(merged, ctx.schema, out)

        # 4. Feature: 파생 특성 생성
        manifest["stage"] = "feature"
        processed = make_features(merged, ctx.schema)

        # 5. Validate: Rule ID 품질 대조 및 선택적 6교시 비교
        manifest["stage"] = "validate"
        result = assess(ctx, clean, rejected, candidates, processed)
        save_report(result, out)
        if result["status"] == "failed":
            raise ValueError("필수 품질 기준 실패: processed.csv 미생성")

        if compare_previous:
            previous = load_stage(ctx, 6, "features.csv")
            pd.testing.assert_frame_equal(
                previous, processed, check_dtype=False, rtol=1e-9, atol=1e-10
            )
            manifest["previous_stage_comparison"] = "pass"
        else:
            manifest["previous_stage_comparison"] = "not_requested"

        # 6. Export: 시각화·가공본 저장·파일 해시 검증
        manifest["stage"] = "export"
        feature_plot(processed, ctx.schema, out)
        export_processed(ctx, result, processed, out)
        manifest["files"] = collect_files(out)
        verify_files(out, manifest["files"])

        manifest.update(
            status=result["status"],
            stage="completed",
            input_rows=result["input_rows"],
            processed_rows=result["processed_rows"],
            processed_columns=result["processed_columns"],
            rejected_rows=result["rejected_rows"],
            duplicate_candidates=result["duplicate_candidates"],
            delivery="review_only",
            approved=False,
        )
    except Exception as exc:
        # 최초 오류 원인 보존 및 실패 실행에서의 가공본 잔존 차단
        manifest.update(
            status="failed",
            error_type=type(exc).__name__,
            error=str(exc),
            delivery="blocked",
            approved=False,
            files={},
        )
        try:
            (out / "processed.csv").unlink(missing_ok=True)
            for name in sorted(inventory(out)):
                manifest["files"][name] = sha256(out / name)
        except Exception as secondary:
            manifest["evidence_error"] = str(secondary)

    # 성공·실패 여부와 무관하게 종료 시각과 최종 매니페스트 기록
    manifest["finished_at"] = datetime.now(UTC).isoformat()
    save_manifest(out, manifest)
    return out, manifest


"""
설계 평가
- 3~7교시 폴더 의존성 없이 단일 패키지 내부 모듈만으로 전체 흐름 오케스트레이션
- 단계명(manifest['stage']) 추적 및 실패 시 가공본 즉시 삭제 구조로 안전한 재실행 보장
"""
