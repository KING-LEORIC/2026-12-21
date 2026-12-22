# DAY 02 · Structured Data Processing 학습 정리

정형 데이터를 신뢰할 수 있게 가공하기 위해 수행한 탐색, Schema·품질관리, 결측·중복 처리, 이상치·정제, 통합·집계, 변환·Feature Engineering, 품질검증, 자동화 파이프라인 구축까지의 전체 학습 흐름을 정리한 문서입니다.

## 과정 개요 및 실습 환경

- **과정명**: 한로 강민준 · AI Agent 엔지니어링 및 서비스 개발
- **일시 및 구성**: `2026.12.21` (8시간, 8교시 × 50분: 이론 165분 + 실습·문서 작성 235분)
- **전체 커리큘럼**: `2026.12.18 ~ 2027.01.15` · 총 19일 · 152시수 (기술교육 140시수 + 취업특강 12시수)
- **개발 환경**: `VS Code` · `Git Bash` · `Windows 11` · `Python venv`
- **필수 패키지**: `pandas`, `numpy`, `openpyxl`, `matplotlib`, `python-dotenv`

```bash
python -m pip install -r ../requirements.txt
python ../check_environment.py
```

실습에는 별도 API 키나 `.env` 설정이 필요하지 않습니다.

### Data Engineering 4일 연계 흐름

| 일자 | 주제 | 핵심 작업 | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| `12/18` (4H + 특강 4H) | API·Web·File 수집 | 출처 확인, 요청/응답 검사, 원천 저장 | 수집 계획서·출처 검토서, 원천·카탈로그·결과보고서 |
| `12/21` (오늘, 8H) | 정형 데이터 전처리 | 결측·중복·자료형·병합·Feature Engineering | 데이터 사전·품질관리 계획서·전처리 설계·결과보고서 |
| `12/22` (8H) | 비정형 데이터 전처리 | 문서·이미지·신호·DICOM 대표 형식 처리 (별도 원천 사용) | 가공 데이터·라벨링 기준서·품질검증 결과·데이터셋 명세서 |
| `12/23` (8H) | ETL · Pipeline | 검증된 데이터·문서 적재 | ETL 설계·적재 결과·변경이력·인수인계서 |
| `12/28` (8H, AI Core · DNN) | 정형 분류·모델 평가 | Split 후 Train에만 fit 기반 변환, 측정값만 입력 | 분류 모델 및 평가 결과 |

## 전체 전처리 흐름

```text
Raw Data (원천 보존)
  → Profiling (구조·통계·품질 현황 파악)
  → Schema & Quality Plan (계약 및 Rule ID 정의)
  → Missing & Duplicate (결측·중복 후보 식별 및 격리 검증)
  → Outlier & Cleaning (업무 규칙 vs 통계 기준 분리, 정제)
  → Integration & Aggregation (Flattening, N:1 Left Join, GroupBy)
  → Transformation & Feature Engineering (단위/시간 변환, 파생 변수, 누수 방지)
  → Validation & Quality Gate (Pass / Review required / Failed / Not checked)
  → Pipeline & Manifest (자동 실행, SHA-256 해시, 실행 이력 기록)
  → Handoff (후속 단계 폴더 전체 인계)
```

- **ETL**: Extract(추출), Transform(변환), Load(적재)의 세 단계로 구성되는 데이터 처리 흐름
- **Manifest**: 실행 시각, 입력·출력 파일 해시, 규칙 버전, 검증 상태를 기록한 실행 이력 문서

## 사용 데이터셋 및 원천 구분

| 데이터셋 | 경로 / 형식 | 규모 | 핵심 특징 및 주의사항 | 교안 원천 SHA-256 |
| :--- | :--- | :--- | :--- | :--- |
| `Iris CSV` | `01_structured/csv/iris/iris.csv` | `150×5` | 측정값 4개 + `target`(0/1/2). 첫 줄 `150,4,setosa,versicolor,virginica`는 메타데이터(일반 헤더 아님). 결측 0개, 동일 측정값 후보 2행(Index `101`, `142`), 초과 1행 | `f13ffa8fdd56fd8e6c8d16d4081a3fbd3114bcd0aae4256c43205169cd9d1449` |
| `Iris XLSX` | `01_structured/excel/iris_measurements.xlsx` | `150×5` | `species` 포함. CSV와 동일한 150개 관측값의 다른 표현이므로 `concat`으로 300행 결합 금지 | `ac1ac32fe3069369f15fd19dde68d03e1465e5932666de29395b263c12154568` |
| `Wine CSV` | `01_structured/csv/wine/wine_measurements.csv` | `178×14` | 결측 0개, 중복 0개. IQR·Z-score·Scaling 시연에 `magnesium` 열 사용 | `cd80158fad3d1e203d61dae242620b02dd5f918e637b5f08381e39e7cf5204` |
| `Dry Bean XLSX` | `01_structured/excel/dry_bean/Dry_Bean_Dataset.xlsx` | `13,611×17` | 시트명 `Dry_Beans_Dataset`(`Citation_Request` 시트 제외). 측정값 16개 + `Class` 7개 품종. 결측 0개. 원문 표기 `AspectRation` 유지. 동일값 후보 136행(68쌍), 초과 68행, 삭제 0행 | `a9efa69741c6c5d95167c962a13da23a456f7e940402a5add12639790e01f714` |
| `cities.geojson` | `02_semi_structured/json/cities.geojson` | 58개 지점 | Natural Earth `FeatureCollection`. `pd.json_normalize(g["features"])`로 평탄화(좌표는 경도, 위도 순) | `f4389a808694a42ef24554fa5484e10910ae9d9b051f8d8c5b9692895ec4220d` |
| 18일 API 파일 (조건부) | Open-Meteo, USGS, NYC 311 등 | 응답별 상이 | Open-Meteo `hourly` 배열 길이·`hourly_units`·`timezone` 확인 후 CSV 변환(예보는 실측값이 아님) | 해당 원천별 확인 |

**Dry Bean 품종별 건수 (합계 `13,611행`)**: `DERMASON 3,546`, `SIRA 2,636`, `SEKER 2,027`, `HOROZ 1,928`, `CALI 1,630`, `BARBUNYA 1,322`, `BOMBAY 522`. 한 쌍당 한 건만 남기는 학습용 사본 정책을 채택할 경우 `13,543행`이 됩니다.

실제 원천 데이터는 수정하지 않고 보존하며, 오류 주입(`bad`, `target=9`)이나 결측 마스킹(Wine `magnesium` 앞 12개 중 3번째 값), 시계열 보간 예시(`09:00=20`, `10:00=NaN`, `11:00=26`)는 모두 교육용 사본 및 예시로 구분하여 다룹니다.

## 교시별 학습 내용

### 1교시 · 데이터 탐색 (`01_data_profiling/`, 25분+25분)

원천 파일은 그대로 두고 구조·내용·품질을 점검하여 문서화하는 단계입니다 (`Raw Data → Profiling → Dictionary → Quality Plan`).

- **점검 구분**: Structure(행·열·dtype·헤더 → `data_profile.json`), Content(기초통계·고유값·분포 → `profile_report.csv`), Quality(결측·중복 후보·비정상 값), Documentation(`reports/data_dictionary.xlsx`)
- **공통 Loader (`common/loaders.py`)**: `load_iris`, `load_wine`, `load_dry_bean`, `load_excel`, `load_geo`를 제공합니다. `load_iris`는 첫 줄 메타데이터를 검사한 뒤 `skiprows=1, header=None`으로 읽고 shape를 검증합니다.
- **프로파일링 (`profile_data.py`)**: `df.shape`, `df.info()`, `df.describe()`(`count`는 결측 제외, `std`는 표본 표준편차)를 활용합니다. Iris 실행 결과는 `{'rows': 150, 'columns': 5, 'missing': 0, 'duplicate_excess': 1}`입니다.
- **Dry Bean 실습**: `python dry_bean.py inspect`(또는 `--day18 "<경로>"`) 실행 후 `bean_profile.py`를 완성하고 `reports/Dry_Bean_검토기록.md`에 기록합니다.

### 2교시 · Schema · 품질관리 (`02_schema_quality/`, 25분+25분)

`dtype`은 현재 읽힌 자료형이고, `Schema`는 필수 열·기대 자료형·허용 범위·필수 여부를 정의한 기대 계약입니다.

- **6대 품질 지표**: Completeness(완전성), Validity(유효성), Uniqueness(유일성), Consistency(일관성), Accuracy(정확성 — 독립 원천 대조 필요), Timeliness(적시성)
- **형 변환 (`cast_types.py`)**: `pd.to_numeric(s, errors="coerce")`를 사용하고 `s.ne("") & s.notna() & x.isna()`로 실제 결측과 변환 실패를 구분합니다. `"001"` 같은 식별자는 숫자 변환 시 선행 0이 유실되므로 주의합니다.
- **스키마 검증 (`validate_schema.py`)**: `np.isfinite()`와 `.gt(0)`으로 `Inf`와 결측을 구분 검사합니다(Iris 유효 `150`, 부적합 `0`).
- **설정 관리 (`schema.json`)**: 규칙 버전(`iris-v1.0`)과 조건을 분리 관리하되, JSON 파일 자체가 검사를 수행하지 않으므로 코드가 읽어야 반영됩니다.

| Rule ID | 대상 / 지표 | 검증 기준 및 처리 정책 |
| :--- | :--- | :--- |
| `COM-001` | 필수 5개 필드 | 결측 0건 (변환 실패도 누락으로 분리) |
| `VAL-001` | 측정값 4개 | 유한한 양수(`np.isfinite` 및 `> 0`), 위반 시 격리 |
| `VAL-002` | `target` | `{0, 1, 2}` 허용, 위반 시 격리 |
| `UNI-001` | `sample_id` / 동일값 | 가공 `sample_id` 중복 0건, 동일 측정값은 후보만 기록 |
| `CON-001` | `target ↔ species` | 매핑 일치 확인 |
| `REC-001` | 건수 보존 / 원천 해시 | `입력 = 정제 + 격리`, 원천 SHA-256 유지 |
| `ACC-001` | 외부 정확성 | 원천 대조·버전 확인 (미검증 시 `review_required`) |
| `OUT-001` | Wine 보조 (`magnesium`) | IQR `k=1.5`, 후보 기록·자동 삭제 금지 |

- **Dry Bean 실습**: `schema.drybean.json`을 대조하며 `Area`, `AspectRation`, `Class`를 확인하고 `Citation_Request` 시트를 제외합니다.

### 3교시 · 결측 · 중복 (`03_missing_duplicate/`, 20분+30분)

- **결측 형태**: `None`, `NaN`, `pd.NA`, 빈 문자열/공백(`""`/`"  "`), `0`(실제 수치와 특수 코드 구분 필요), Sentinel(`-999`, `N/A`)
- **결측 메커니즘**: `MCAR`(무작위 전송 오류), `MAR`(특정 장비 등 관측 변수로 설명 가능), `MNAR`(높은 실제 값 입력 회피 등 미관측 값과 관련). 관측 데이터만으로는 확정할 수 없습니다.
- **결측률 계산 (`missing_report.py`)**: `df.isna().sum()`, `df.isna().mean() * 100` (빈 데이터 입력 시 측정 불가하므로 예외 발생). Iris는 750셀 중 결측 0개입니다.
- **처리 정책**: Drop/Quarantine, Mean/Median(학습 시 Train에만 fit), Mode/Unknown, Forward Fill(시계열), Interpolation(미래값 누수 주의), Retain
- **시계열 교육용 예시**: `09:00=20`, `10:00=NaN`, `11:00=26`일 때 Forward Fill은 `20`, Linear Interpolation은 `23`입니다. Wine `magnesium` 앞 12개 중 3번째 값 마스킹 시연에서는 행 순서가 시간 순서가 아니므로 FFill·보간을 적용하지 않습니다.
- **중복 판별 (`detect_duplicates.py`)**: `Exact Duplicate`(비교 필드 모두 동일)와 `Key Duplicate`(식별 Key 동일)를 구분합니다. `sample_id` 추가 후 전체 행으로 비교하면 후보를 놓치므로 `subset`을 명시해야 합니다.
  - Iris 동일 측정값 후보: `duplicated(subset=COLS, keep=False)` → `2행`(Index `101`, `142`: `5.8, 2.7, 5.1, 1.9, 2.0`), 기본 `keep="first"` → 초과 `1행`. 본 처리에서는 `150행`을 보존합니다.
- **격리 테스트 (`quarantine.py`)**: 오류 2개를 주입한 테스트 사본(`bad`, `target=9`) 검증 시 입력 `150` / 정상 `148` / 격리 `2`이며, `assert len(fixture) == int(good.sum()) + len(rejected)`로 보존을 확인합니다.
- **Dry Bean 실습**: `python dry_bean.py review`와 `bean_duplicates.py`로 `candidates.csv`(`136행`, 초과 `68행`, 삭제 `0행`)를 산출합니다.

### 4교시 · 이상치 · 정제 (`04_outlier_cleaning/`, 25분+25분)

업무 규칙(`Domain Rule`, 예: Iris 음수/`inf`는 `VAL-001` 위반)과 통계 기준(`Statistical Rule`, 예: Wine `magnesium` 큰 값은 검토 후보)을 분리합니다.

- **IQR (`detect_outliers.py`, `OUT-001`)**: `IQR = Q3 - Q1`, `Lower = Q1 - k * IQR`, `Upper = Q3 + k * IQR`. 판정 경계(Fence)와 실제 최외곽 관측값(Whisker)을 구분합니다.
  - **Wine `magnesium` 실측값**: `Q1 = 88.0`, `Q3 = 107.0`, `IQR = 19.0`, `k = 1.5`, `Lower fence = 59.5`, `Upper fence = 135.5` → 후보 4행 `[136.0, 139.0, 151.0, 162.0]`
- **Z-score**: `(s - s.mean()) / s.std(ddof=0)`. 표준편차가 `0`이면 계산할 수 없고 극단값 영향을 받기 쉬우며, 정규분포에 가까울 때 해석이 용이합니다.
- **정제 정책**: 유지(Retain), 격리(Quarantine), 삭제(Drop), Clipping(원천값 변경이므로 승인 없이 금지). Wine 원천 후보는 유지합니다.
- **산출물 분리**: `cleaned.csv`, `rejected_rows.csv`, `outlier_candidates.csv`, `preprocessing_design.docx`. 항상 `입력 행 수 = 정제 행 수 + 격리 행 수`를 유지합니다.
- **Dry Bean 실습**: Wine의 IQR 경계를 콩 면적에 적용하지 않고 `13,611행`을 유지합니다.

### 5교시 · 통합 · 집계 (`05_data_integration/`, 20분+30분)

- **통합 방식**: `Concatenation`(축 방향 연결), `Join/Merge`(공통 Key 결합), `Flattening`(중첩 구조 평탄화), `Aggregation`(그룹 요약)
- **중첩 JSON (`flatten_geo.py`)**: `cities.geojson`에서 `FeatureCollection` 확인 후 `pd.json_normalize`로 `id`, `properties.name`, `geometry.type`을 추출해 `cities.csv`(58행)로 저장합니다.
- **API 응답 변환 (`weather_to_table.py`)**: Open-Meteo `hourly` 배열 길이 일치 검증 후 `pd.to_datetime(..., errors="raise")`를 거쳐 `weather_hourly.csv`로 변환합니다.
- **Join 검증 (`merge_labels.py`)**: Inner / Left / Outer와 Cardinality(`1:1`, `N:1`, `1:N`, `N:M` 행 증가 주의)를 확인합니다. `merge(validate="many_to_one", indicator=True)`로 Lookup Key 고유성과 `_merge`(`both`, `left_only`, `right_only`)를 검증합니다.
  - Iris `target → species` N:1 Left Join 결과: `both 150`, `left_only 0`, `right_only 0` → `merged.csv`(`150×6`)
- **집계 (`aggregate.py`)**: `df.groupby("target").agg(...)`로 `class_summary.csv`(3행)를 생성합니다. 정답 라벨 집계값을 예측 입력 Feature로 사용하면 누수가 발생합니다.

| species | sepal_length_cm | sepal_width_cm | petal_length_cm | petal_width_cm | target |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `setosa` | `5.006` | `3.428` | `1.462` | `0.246` | `0.0` |
| `versicolor` | `5.936` | `2.770` | `4.260` | `1.326` | `1.0` |
| `virginica` | `6.588` | `2.974` | `5.552` | `2.026` | `2.0` |

- **Dry Bean 실습**: `Class` 열에 이미 품종명이 들어 있으므로 Iris 대응표를 적용하지 않습니다.

### 6교시 · 변환 · Feature (`06_feature_engineering/`, 20분+30분)

`Transformation`은 형식·타입·단위 변환이고, `Feature Engineering`은 모델 입력 특성 생성·개선입니다.

- **단위·시간 변환**: 단위 혼용을 금지합니다(Iris 첫 행: `5.1 cm → 51 mm`, `1.4 cm → 14 mm`, `0.2 cm → 2 mm`). 시간 변환 예시 `2026-12-18T09:00` (`Asia/Seoul`) → `2026-12-18T00:00:00Z`에서는 원본 시각과 timezone을 보존합니다.
- **Categorical Encoding**: 순서 없는 범주는 One-Hot(0/1 열)으로 변환하되 정답 라벨(`target`, `species`)은 입력 `X`에 넣지 않습니다.
- **Scaling**: Standardization(평균·표준편차)과 Min-Max(최소·최대)는 **Train에만 `fit`**, Valid/Test에는 `transform`만 수행합니다.
- **파생 변수 (`make_features.py`, `reports/feature_definition.xlsx`)**: 분모 `> 0` 및 `np.isfinite` 검사를 거쳐 생성합니다(`features.csv`, `150×7`).
  - `petal_area_proxy = petal_length_cm * petal_width_cm` (첫 행: `1.4 × 0.2 = 0.28`)
  - `petal_ratio = petal_length_cm / petal_width_cm` (첫 행: `1.4 / 0.2 = 7.0`)
- **Data Leakage 방지**: `Split → Fit(Train) → Transform(Train/Valid/Test) → Evaluate` 순서를 지킵니다. 전체 데이터 평균 대체/스케일링 금지, `target`/`species`/`sample_id` 입력 제외, 미래 시계열 값 사용 금지, 동일값/개체가 양쪽 Split에 흩어지지 않도록 점검합니다.
- **Dry Bean 실습**: Iris 파생 특성은 Iris에만 생성하고, Dry Bean은 원본 수치 16개와 `Class`, `sample_id`의 역할을 구분합니다.

### 7교시 · 품질검증 (`07_data_validation/`, 15분+35분)

- **판정 상태 4가지**: `Pass`, `Review required`, `Failed`, `Not checked`. 빈 데이터(`all()`이 `True`를 반환할 수 있음)나 검사 생략을 성공으로 기록하지 않습니다.
- **Iris 실제 품질 지표**:
  - 완전성: `1 − 0/750 = 100%`
  - 유효성: `150/150 = 100%`
  - 식별자 유일성: `150/150 = 100%`
  - 중복 후보: `2/150 = 1.33%` (초과 중복행 `1/150 = 0.67%`)
  - 격리율: `0/150 = 0%`
- **검증 결과 (`quality_check.py` → `quality_report.json`)**: `COM-001`, `VAL-001`, `VAL-002` 통과(`true`), `duplicate_candidates: 2`, `external_accuracy: "not_verified"`.
- **원천 대조 (`compare_sources.py`)**: Iris CSV vs XLSX를 `np.allclose(..., rtol=0, atol=1e-12)`로 비교하면 측정값·라벨 일치 `True`이나, 독립적인 측정 정확성 증명은 아닙니다.
- **Test Fixture 점검 항목**: 정상 Iris, 결측/문자열 오류, `target=9`, 측정값 `0`/`inf`, 빈 DataFrame, `sample_id` 중복
- **실패 대응 및 Quality Gate**: `Detect → Investigate → Correct → Retest` 흐름을 따릅니다. 기술 기준을 통과하더라도 출처·중복 후보·미검증 항목이 있으면 최종 상태를 `review_required`로 유지합니다.

### 8교시 · 전처리 Pipeline (`08_preprocessing_pipeline/`, 15분+35분)

파이프라인은 `Load → Clean(격리·후보 기록) → Map → Feature → Validate(실패 시 중단, processed.csv 미생성) → Export + Manifest` 순서로 실행합니다.

- **기존 단일 스크립트 (`run_preprocessing.py`)**: `--input`(기본 `IRIS`), `--out`(기본 `outputs`), `RULE_VERSION = "iris-v1.0"`, `tempfile.mkdtemp(prefix="preprocess_", dir=out_root)`로 실행별 폴더 생성, SHA-256 해시 기록, `try/except/finally`로 성공·실패 무관하게 `preprocessing_manifest.json` 생성, 실패 시 `SystemExit(1)`.
- **모듈화 리팩터링 구조 (`08_preprocessing_pipeline/`)**: 기존 파일은 `legacy/`로 이동하고 단계별 책임을 `pipeline/` 패키지로 분리했습니다.

```text
08_preprocessing_pipeline/
├── legacy/
│   ├── bean_transfer.py
│   ├── run_preprocessing.py
│   └── verify_outputs.py
└── pipeline/
    ├── __init__.py
    ├── load.py
    ├── clean.py
    ├── map.py
    ├── feature.py
    ├── validate.py
    ├── export.py
    ├── verify.py
    ├── runner.py
    └── cli.py
```

```bash
python -m pipeline.cli run
python -m pipeline.cli verify
```

> `common/plotting.py`에서 `matplotlib`을 import하므로, 실행 전 가상환경 활성화 및 패키지 설치(`python -m pip install -r ../requirements.txt`) 여부를 확인해야 합니다.

- **Dry Bean 인계 실습**: `python dry_bean.py handoff`, `python dry_bean.py verify` 및 `bean_transfer.py`를 통해 `outputs/dry_bean/latest.json` 폴더 전체(`13,611×18`, `review_required`, `approved=false`)를 후속 단계에 전달합니다.

## 실행 결과 요약 (Iris · Dry Bean)

### Iris 실제 실행 결과 (`iris-v1.0`)

| 항목 | 값 | 비고 |
| :--- | :--- | :--- |
| 입력 규모 | `150행 × 5열` | `semester_02_datasets/01_structured/csv/iris/iris.csv` |
| 출력 규모 | `150행 × 9열` | `sample_id`, 측정값 4개, `target`, `species`, `petal_area_proxy`, `petal_ratio` |
| 격리 행 수 / 결측 셀 | `0행` / `0셀` | `COM-001`, `VAL-001`, `VAL-002`, `CON-001`, `REC-001` 통과 |
| 동일 측정값 후보 | `2행` (초과 `1행`) | `UNI-001` `same_value_candidates` → `review_required` |
| 최종 판정 / 승인 | `review_required` / `false` | 원천 변경 없음(`source_unchanged: true`) |
| 교안 Manifest 시각 예시 | `2026-12-09T09:02:41.740629+00:00` ~ `09:02:41.759110+00:00` | 실행별 임시 폴더 및 해시 자동 기록 |

실행 시 확인한 `quality_report.json`의 원천 해시(`f9e3809b56cc0f2f2f69554b7a0ea04e94d0e2c21343c86593eaf5581551dab6`)와 스키마 해시(`03e0182fb447e2c0bf8325a05cc1ab9af63ccd6e624bcc6ccc992a68ce628043`)는 교안 표기 원천 해시와 별도 환경 재사용본 기준으로 관리했습니다.

### 자동 생성 산출물 (파이프라인 출력)

- `cleaned.csv`, `duplicate_candidates.csv`, `processed.csv`, `quality_report.json`, `rejected_rows.csv`, `validation_results.csv`, `preprocessing_manifest.json`
- Dry Bean 검토 기록 예시 `processed.csv` SHA-256: `35728f9ef0d53b1969b6867cbdc16607fd95044ba92f5826ecbdeb39cd980bbd`

## 실습 폴더 구조 및 최종 제출 문서

### 전체 실습 폴더 구성 (`01_basic/` 예시)

`01_data_profiling/` ~ `08_preprocessing_pipeline/`, `dry_bean.py`, `project.drybean.json`, `outputs/dry_bean/`, `common/`, `data/raw/`, `reports/`, `README.md`

### 최종 제출 문서 (`reports/`)

| 파일명 | 문서명 | 형식 | 작성 교시 |
| :--- | :--- | :--- | :--- |
| `reports/data_dictionary.xlsx` | 데이터 사전 | Excel | 1·6교시 |
| `reports/data_profiling_report.docx` | 데이터 탐색 결과보고서 | Word | 1교시 |
| `reports/data_quality_plan.docx` | 데이터 품질관리 계획서 | Word | 2교시 (기준 변경 시 갱신) |
| `reports/preprocessing_design.docx` | 데이터 전처리 설계서 | Word | 2교시 초안, 3~6교시 갱신 |
| `reports/data_mapping.xlsx` | 데이터 Mapping 정의서 | Excel | 5교시 (설계서 통합 가능) |
| `reports/feature_definition.xlsx` | Feature 정의서 | Excel | 6교시 (사전/설계서 통합 가능) |
| `reports/quality_assessment_report.docx` | 품질검증 결과보고서 | Word | 7교시 |
| `reports/preprocessing_report.docx` | 전처리 결과보고서 | Word | 8교시 |
| `reports/dataset_specification.docx` | 데이터셋 명세서 초안 | Word | 8교시 |
| `reports/Dry_Bean_검토기록.md` | Dry Bean 검토 기록 | Markdown | 1·3·8교시 실습 병행 |

## 참고 자료

- Iris (`scikit-learn`): https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_iris.html
- Iris XLSX (UCI): https://archive.ics.uci.edu/dataset/53/iris
- Wine (UCI): https://archive.ics.uci.edu/dataset/109/wine
- Dry Bean (UCI, CC BY 4.0): https://archive.ics.uci.edu/dataset/602/dry+bean+dataset (DOI: https://doi.org/10.24432/C50S4B, License: https://creativecommons.org/licenses/by/4.0/)
- Natural Earth 이용약관: https://www.naturalearthdata.com/about/terms-of-use/
- pandas API Reference: https://pandas.pydata.org/docs/reference/index.html
- pandas User Guide: https://pandas.pydata.org/docs/user_guide/index.html
- NumPy User Guide: https://numpy.org/doc/stable/user/index.html
- scikit-learn Common pitfalls (Data leakage): https://scikit-learn.org/stable/common_pitfalls.html
- Open-Meteo Forecast API: https://open-meteo.com/en/docs
- USGS Earthquake API: https://earthquake.usgs.gov/fdsnws/event/1/
- NYC Open Data 311: https://data.cityofnewyork.us/d/erm2-nwe9
