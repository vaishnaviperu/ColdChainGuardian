"""Day 27: API service for weather, routing and context assessment."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from backend.agents.context_aware_risk_agent import (
    ContextAwareRiskAssessmentAgent,
)
from backend.optimization.route_planner import RoutePlanner


PROJECT_ROOT = Path(__file__).resolve().parents[2]

WEATHER_FILE = (
    PROJECT_ROOT
    / "data/external/weather/bengaluru_forecast_hourly.csv"
)

WEATHER_TIMEZONE = ZoneInfo("Asia/Kolkata")


class ContextService:
    """Expose external operational context to the FastAPI application."""

    def __init__(self):
        self.risk_agent = ContextAwareRiskAssessmentAgent()
        self.route_planner = RoutePlanner(use_osrm=True)

    def weather_forecast(self) -> dict:
        if not WEATHER_FILE.exists():
            raise FileNotFoundError(
                "Saved Bengaluru weather forecast was not found."
            )

        dataframe = pd.read_csv(WEATHER_FILE)

        if dataframe.empty or "time" not in dataframe.columns:
            raise ValueError("Weather forecast file is empty or invalid.")

        dataframe["time"] = pd.to_datetime(
            dataframe["time"],
            errors="coerce",
        )

        dataframe = dataframe.dropna(subset=["time"])

        if dataframe.empty:
            raise ValueError("No valid weather timestamps were found.")

        now = datetime.now(WEATHER_TIMEZONE).replace(tzinfo=None)

        future = dataframe[dataframe["time"] >= now]

        if future.empty:
            selected = dataframe.iloc[-1]
            selection_type = "LAST_AVAILABLE_FORECAST"
        else:
            selected = future.iloc[0]
            selection_type = "NEXT_AVAILABLE_FORECAST"

        def value(column):
            if column not in selected.index:
                return None

            result = selected[column]

            return None if pd.isna(result) else float(result)

        return {
            "location": "Bengaluru, Karnataka, India",
            "time": selected["time"].isoformat(),
            "source": "Open-Meteo Forecast API",
            "source_type": "FORECAST",
            "selection_type": selection_type,
            "temperature_2m": value("temperature_2m"),
            "relative_humidity_2m": value("relative_humidity_2m"),
            "apparent_temperature": value("apparent_temperature"),
            "precipitation": value("precipitation"),
            "rain": value("rain"),
            "wind_speed_10m": value("wind_speed_10m"),
            "weather_code": value("weather_code"),
            "cloud_cover": value("cloud_cover"),
        }

    def route_estimate(
        self,
        origin: str,
        destination: str,
    ) -> dict:

        route = self.route_planner.plan(origin, destination)

        return {
            "origin": origin,
            "destination": destination,
            "nodes": route.nodes,
            "distance_km": route.distance_km,
            "travel_minutes": route.travel_minutes,
            "source": "OSRM",
            "road_network_source": "OpenStreetMap",
            "live_traffic": False,
            "attribution": "© OpenStreetMap contributors",
        }

    def assess_context(
        self,
        reading: dict,
        route: dict,
    ) -> dict:

        weather = self.weather_forecast()

        return self.risk_agent.assess(
            reading=reading,
            weather=weather,
            route=route,
        )
