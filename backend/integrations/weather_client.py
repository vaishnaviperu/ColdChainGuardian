
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import pandas as pd


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data/external/weather"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

LATITUDE = 12.9716
LONGITUDE = 77.5946

LOCATION_NAME = "Bengaluru, Karnataka, India"
TIMEZONE = "Asia/Kolkata"

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "rain",
    "wind_speed_10m",
    "wind_gusts_10m",
    "weather_code",
    "cloud_cover",
]


# --------------------------------------------------
# API REQUEST
# --------------------------------------------------

def fetch_weather():

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": ",".join(WEATHER_VARIABLES),
        "forecast_days": 7,
        "timezone": TIMEZONE,
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    url = f"{FORECAST_URL}?{urlencode(params)}"

    request = Request(
        url,
        headers={
            "User-Agent": "ColdChainGuardian/1.0"
        },
    )

    print("\nConnecting to Open-Meteo...")
    print(f"Location: {LOCATION_NAME}")
    print(f"Coordinates: {LATITUDE}, {LONGITUDE}")

    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        raise RuntimeError(
            f"Weather API HTTP error: {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"Weather API connection failed: {error.reason}"
        ) from error

    if payload.get("error"):
        raise RuntimeError(
            payload.get("reason", "Unknown API error")
        )

    return payload


# --------------------------------------------------
# VALIDATE AND TRANSFORM
# --------------------------------------------------

def transform_weather(payload):

    hourly = payload.get("hourly")

    if not hourly or "time" not in hourly:
        raise ValueError("API response has no hourly time data.")

    expected_rows = len(hourly["time"])

    if expected_rows == 0:
        raise ValueError("API returned an empty forecast.")

    for variable in WEATHER_VARIABLES:

        if variable not in hourly:
            raise ValueError(
                f"Missing weather variable: {variable}"
            )

        if len(hourly[variable]) != expected_rows:
            raise ValueError(
                f"Invalid array length for {variable}"
            )

    dataframe = pd.DataFrame(hourly)

    dataframe["time"] = pd.to_datetime(
        dataframe["time"],
        errors="coerce",
    )

    if dataframe["time"].isna().any():
        raise ValueError("Invalid timestamps in weather response.")

    if dataframe["time"].duplicated().any():
        raise ValueError("Duplicate weather timestamps detected.")

    dataframe["location"] = LOCATION_NAME
    dataframe["latitude"] = LATITUDE
    dataframe["longitude"] = LONGITUDE
    dataframe["timezone"] = TIMEZONE

    dataframe = dataframe.sort_values("time").reset_index(
        drop=True
    )

    return dataframe


# --------------------------------------------------
# SAVE RESULTS
# --------------------------------------------------

def save_weather(payload, dataframe):

    raw_path = OUTPUT_DIR / "bengaluru_forecast_raw.json"

    csv_path = OUTPUT_DIR / "bengaluru_forecast_hourly.csv"

    metadata_path = OUTPUT_DIR / "bengaluru_weather_metadata.json"

    with open(raw_path, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)

    dataframe.to_csv(
        csv_path,
        index=False,
    )

    metadata = {
        "location": LOCATION_NAME,
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "timezone": TIMEZONE,
        "source": "Open-Meteo Forecast API",
        "endpoint": FORECAST_URL,
        "forecast_rows": len(dataframe),
        "forecast_start": str(dataframe["time"].min()),
        "forecast_end": str(dataframe["time"].max()),
        "weather_variables": WEATHER_VARIABLES,
        "units": {
            "temperature": "Celsius",
            "relative_humidity": "%",
            "precipitation": "mm",
            "wind_speed": "km/h",
            "cloud_cover": "%",
            "weather_code": "WMO code",
        },
    }

    with open(
        metadata_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metadata, file, indent=2)

    return raw_path, csv_path, metadata_path


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n" + "=" * 65)
    print("COLDCHAIN GUARDIAN - DAY 22")
    print("REAL WEATHER INTEGRATION")
    print("=" * 65)

    payload = fetch_weather()

    dataframe = transform_weather(payload)

    raw_path, csv_path, metadata_path = save_weather(
        payload,
        dataframe,
    )

    print("\nWEATHER INTEGRATION SUCCESSFUL")
    print("-" * 65)

    print("Rows collected:", len(dataframe))
    print("Columns collected:", len(dataframe.columns))

    print("\nWeather variables:")
    print(", ".join(WEATHER_VARIABLES))

    print("\nForecast period:")
    print("Start:", dataframe["time"].min())
    print("End:", dataframe["time"].max())

    print("\nMissing values:")
    print(
        dataframe[WEATHER_VARIABLES]
        .isna()
        .sum()
        .to_string()
    )

    print("\nSample weather records:")
    print(
        dataframe[
            ["time"] + WEATHER_VARIABLES[:7]
        ].head(5).to_string(index=False)
    )

    print("\nGenerated files:")
    print(raw_path)
    print(csv_path)
    print(metadata_path)

    print("\nDAY 22 WEATHER INTEGRATION COMPLETED")


if __name__ == "__main__":
    main()

