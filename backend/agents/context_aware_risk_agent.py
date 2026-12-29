"""Day 24: Context-aware cold-chain risk assessment.

Combines the existing sensor-based assessment with separate weather
and route context indicators.

Weather and route scores are experimental operational indicators.
They do not establish product damage or pharmaceutical stability.
"""

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any, Mapping

from backend.agents.risk_assessment_agent import RiskAssessmentAgent


@dataclass(frozen=True)
class ContextRiskConfig:
    hot_weather_c: float = 30.0
    very_hot_weather_c: float = 35.0
    high_humidity_percent: float = 80.0
    heavy_precipitation_mm: float = 2.0
    long_route_minutes: float = 30.0
    very_long_route_minutes: float = 60.0


class ContextAwareRiskAssessmentAgent:
    """Keep sensor risk and operational context independently explainable."""

    def __init__(
        self,
        config: ContextRiskConfig | None = None,
        sensor_agent: RiskAssessmentAgent | None = None,
    ) -> None:
        self.config = config or ContextRiskConfig()
        self.sensor_agent = sensor_agent or RiskAssessmentAgent()

        if (
            self.config.hot_weather_c
            >= self.config.very_hot_weather_c
        ):
            raise ValueError("Very-hot threshold must exceed hot threshold.")

        if (
            self.config.long_route_minutes
            >= self.config.very_long_route_minutes
        ):
            raise ValueError("Very-long route threshold must exceed long route.")

    @staticmethod
    def _number(
        data: Mapping[str, Any],
        key: str,
        default: float | None = None,
    ) -> float | None:
        value = data.get(key, default)

        if value is None:
            return None

        try:
            result = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{key} must be numeric.") from None

        if not isfinite(result):
            raise ValueError(f"{key} must be finite.")

        return result

    def assess(
        self,
        reading: Mapping[str, Any],
        weather: Mapping[str, Any],
        route: Mapping[str, Any],
    ) -> dict[str, Any]:

        # Preserve the original sensor-only assessment.
        sensor_result = self.sensor_agent.assess(reading)

        cfg = self.config
        context_score = 0
        reasons = []

        # Weather context
        ambient = self._number(
            weather, "temperature_2m"
        )
        humidity = self._number(
            weather, "relative_humidity_2m"
        )
        precipitation = self._number(
            weather, "precipitation", 0.0
        )

        if humidity is not None and not 0 <= humidity <= 100:
            raise ValueError("Relative humidity must be between 0 and 100.")

        if precipitation is not None and precipitation < 0:
            raise ValueError("Precipitation cannot be negative.")

        if ambient is not None:
            if ambient >= cfg.very_hot_weather_c:
                context_score += 20
                reasons.append("VERY_HOT_AMBIENT_WEATHER")
            elif ambient >= cfg.hot_weather_c:
                context_score += 10
                reasons.append("HOT_AMBIENT_WEATHER")

        if humidity is not None and humidity >= cfg.high_humidity_percent:
            context_score += 5
            reasons.append("HIGH_AMBIENT_HUMIDITY")

        if (
            precipitation is not None
            and precipitation >= cfg.heavy_precipitation_mm
        ):
            context_score += 5
            reasons.append("HEAVY_PRECIPITATION")

        # Route context
        duration = self._number(
            route, "travel_minutes"
        )
        distance = self._number(
            route, "distance_km"
        )

        if duration is None or duration < 0:
            raise ValueError("Route travel_minutes must be non-negative.")

        if distance is not None and distance < 0:
            raise ValueError("Route distance_km cannot be negative.")

        if duration >= cfg.very_long_route_minutes:
            context_score += 20
            reasons.append("VERY_LONG_ESTIMATED_ROUTE")
        elif duration >= cfg.long_route_minutes:
            context_score += 10
            reasons.append("LONG_ESTIMATED_ROUTE")

        context_score = min(context_score, 50)

        if context_score >= 30:
            context_level = "HIGH"
        elif context_score >= 10:
            context_level = "MODERATE"
        else:
            context_level = "LOW"

        if not reasons:
            reasons.append("NO_CONFIGURED_CONTEXT_TRIGGER_DETECTED")

        return {
            "batch_id": sensor_result.batch_id,
            "sensor_assessment": sensor_result.to_dict(),
            "context_assessment": {
                "context_score": context_score,
                "context_level": context_level,
                "reason_codes": reasons,
            },
            "weather_context": {
                "ambient_temperature_c": ambient,
                "relative_humidity_percent": humidity,
                "precipitation_mm": precipitation,
                "forecast_timestamp": weather.get("time"),
                "source_type": weather.get(
                    "source_type", "unspecified"
                ),
            },
            "route_context": {
                "distance_km": distance,
                "estimated_duration_minutes": duration,
                "source": route.get("source", "unspecified"),
            },
            "interpretation": (
                "Sensor risk and operational context are reported "
                "separately. Context score is an experimental "
                "simulation indicator, not a validated product-risk "
                "or pharmaceutical stability assessment."
            ),
        }
