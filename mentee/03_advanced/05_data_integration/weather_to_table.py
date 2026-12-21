# OS 독립적 경로 계산과 입력 파일 경로 처리를 위한 유틸리티
# - Path : 프로젝트 루트 기준 상위 경로 계산 및 CLI 파일 경로 타입 지정
# 상위 패키지 모듈을 런타임에 참조하기 위한 파이썬 탐색 경로 제어
import sys
from pathlib import Path

# 단일 스크립트 직접 실행 시에도 공통 모듈(common)을 불러올 수 있도록 상위 폴더를 탐색 경로에 추가
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 변환 대상 JSON 파일 경로를 명령행 인자로 받기 위한 파서
import argparse

# 로컬 저장된 Open-Meteo 예보 JSON 파일을 파싱하기 위한 표준 라이브러리
import json

# 시계열 변환·수치 검증·일자별 집계를 위한 데이터 처리 라이브러리
# - pd : DataFrame 생성, datetime·수치 강제 변환, groupby 집계에 활용
import pandas as pd

# 산출물 저장 경로·CSV/JSON 기록·해시·논리 경로 변환 유틸리티
# - output : 5교시 산출물 저장 디렉터리 경로 반환
# - write_json : 예보 원천 메타정보 JSON 저장
# - save_csv : 시간별·일별 기상 표 CSV 저장
# - sha256 : 원본 JSON 파일 무결성 해시 산출
# - logical_path : 절대 경로를 기록용 논리 경로로 정규화
from common.config import logical_path, output, save_csv, sha256, write_json

# 공통 스타일이 적용된 Matplotlib 핸들과 파일 저장 유틸리티
# - plt : 시간별 기온 예보 추세 그래프 렌더링
# - save_figure : 일관된 옵션으로 PNG 산출물 저장
from common.plotting import plt, save_figure

"""로컬 Open-Meteo 예보 JSON을 검증·정규화해 시간별/일별 CSV, 메타 JSON, 기온 그래프를 생성하는 모듈"""


def convert(source):
    """Open-Meteo JSON의 배열 길이·단위·시간대·시각 중복을 검증해 시간순 정렬된 DataFrame과 단위를 반환하는 함수"""
    # Windows 환경 BOM 포함 UTF-8 파일도 안전하게 읽기 위해 utf-8-sig 사용
    raw = json.loads(source.read_text(encoding="utf-8-sig"))
    h = raw["hourly"]
    keys = ["time", "temperature_2m", "precipitation"]

    # 시계열 필드 간 길이 불일치나 빈 예보 응답을 조기 차단해 잘못된 매핑 방지
    if len({len(h[k]) for k in keys}) != 1 or not h["time"]:
        raise ValueError("배열 길이 불일치 또는 빈 예보")

    units = raw["hourly_units"]
    # 단위·시간대 메타정보 누락 시 해석 불가 데이터 생성을 막기 위한 가드
    if not all(k in units for k in keys) or not raw.get("timezone"):
        raise ValueError("시간대 또는 단위 정보 없음")

    df = pd.DataFrame({k: h[k] for k in keys})
    # 잘못된 시각 문자열을 조용히 NaT로 흘리지 않도록 즉시 예외 발생(errors="raise")
    df["time"] = pd.to_datetime(df["time"], errors="raise")
    # 동일 시각 중복 시 시계열 집계 왜곡을 방지하기 위한 중복 차단
    if df.time.duplicated().any():
        raise ValueError("예보 시각 중복")

    df["timezone"] = raw["timezone"]
    # 기온·강수량의 비수치 혼입을 즉시 감지해 품질 신뢰성 확보
    df["temperature_2m"] = pd.to_numeric(df["temperature_2m"], errors="raise")
    df["precipitation"] = pd.to_numeric(df["precipitation"], errors="raise")
    # 후속 시계열 출력·시각화의 일관성을 보장하기 위해 시각 오름차순 정렬 후 반환
    return df.sort_values("time"), units


def main():
    """CLI로 받은 JSON 경로를 변환해 시간별·일별 기상 산출물과 추세 그래프를 weather 하위 폴더에 저장하는 진입 함수"""
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    args = p.parse_args()

    df, units = convert(args.source)
    # 주 프로젝트 산출물과 혼재되지 않도록 weather 전용 하위 경로로 격리
    out = output(5) / "weather"
    save_csv(df, out / "weather_hourly.csv")

    # 시간별 예보를 날짜 단위로 요약해 일평균·최저·최고 기온 및 관측 건수 확인
    daily = (
        df.assign(date=df.time.dt.date)
        .groupby("date")["temperature_2m"]
        .agg(["mean", "min", "max", "count"])
        .reset_index()
    )
    save_csv(daily, out / "weather_daily.csv")

    # 실측 관측값이 아닌 예보 데이터임을 kind 필드에 명시해 후속 오용 방지
    write_json(
        out / "weather_source.json",
        {
            "source": logical_path(args.source),
            "sha256": sha256(args.source),
            "timezone": df.timezone.iloc[0],
            "units": units,
            "kind": "forecast_not_observation",
            "rows": len(df),
        },
    )

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(df.time, df.temperature_2m, label="Forecast")
    ax.set(
        title="Open-Meteo hourly forecast",
        xlabel=df.timezone.iloc[0],
        ylabel=f"Temperature ({units['temperature_2m']})",
    )
    ax.legend()
    # 긴 타임스탬프 라벨 겹침을 방지하기 위한 x축 날짜 자동 회전
    fig.autofmt_xdate()
    save_figure(fig, out / "figures/weather_temperature.png")
    print(daily)


# 모듈 임포트 시 의도치 않은 자동 실행 방지를 위한 진입점 보호
if __name__ == "__main__":
    main()


"""배열 정합성·단위·시간대·시각 중복을 엄격 검증하고 예보 출처 메타를 격리 기록해 데이터 신뢰성을 확보한 구조"""
