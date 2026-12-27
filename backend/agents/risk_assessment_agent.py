"""Deterministic, explainable risk assessment for cold-chain telemetry.

The default 2–8 °C operating band and scoring weights are illustrative
simulation settings only. Configure them for the scenario being simulated.
This module does not determine pharmaceutical product stability or authorize
release/discard decisions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any, Mapping


@dataclass(frozen=True)
class RiskConfig:
    min_temperature_c: float = 2.0
    max_temperature_c: float = 8.0
    severe_margin_c: float = 2.0
    short_excursion_min: float = 5.0
    medium_excursion_min: float = 15.0
    long_excursion_min: float = 30.0
    high_exposure_c_min: float = 30.0
    critical_exposure_c_min: float = 90.0
    rising_rate_c_per_min: float = 0.2
    anomaly_probability_watch: float = 0.6
    anomaly_probability_high: float = 0.8

    def __post_init__(self) -> None:
        if self.min_temperature_c >= self.max_temperature_c:
            raise ValueError("min_temperature_c must be below max_temperature_c")
        if self.severe_margin_c < 0:
            raise ValueError("severe_margin_c cannot be negative")
        if not (0 <= self.anomaly_probability_watch <= 1):
            raise ValueError("anomaly_probability_watch must be between 0 and 1")
        if not (0 <= self.anomaly_probability_high <= 1):
            raise ValueError("anomaly_probability_high must be between 0 and 1")
        if self.anomaly_probability_watch > self.anomaly_probability_high:
            raise ValueError("watch probability cannot exceed high probability")


@dataclass(frozen=True)
class RiskAssessment:
    asset_id: str
    batch_id: str
    risk_score: int
    risk_level: str
    recommended_action: str
    reason_codes: tuple[str, ...]
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["reason_codes"] = list(self.reason_codes)
        return result


class RiskAssessmentAgent:
    """Convert one telemetry snapshot plus exposure context into a risk result."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()

    @staticmethod
    def _number(record: Mapping[str, Any], key: str, default: float) -> float:
        value = record.get(key, default)
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"'{key}' must be numeric; received {value!r}") from None
        if not isfinite(number):
            raise ValueError(f"'{key}' must be a finite number")
        return number

    @staticmethod
    def _boolean(record: Mapping[str, Any], key: str, default: bool = False) -> bool:
        value = record.get(key, default)
        if isinstance(value, bool):
            return value
        if value in (0, 1):
            return bool(value)
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "on"}:
                return True
            if normalized in {"false", "0", "no", "off", ""}:
                return False
        raise ValueError(f"'{key}' must be a boolean-like value")

    def assess(self, reading: Mapping[str, Any]) -> RiskAssessment:
        cfg = self.config
        temperature = self._number(reading, "temperature", 5.0)
        excursion_duration = self._number(reading, "excursion_duration_min", 0.0)
        cumulative_exposure = self._number(reading, "cumulative_exposure_c_min", 0.0)
        temperature_rate = self._number(reading, "temperature_rate", 0.0)
        anomaly_probability = self._number(reading, "anomaly_probability", 0.0)
        cooling_on = self._boolean(reading, "cooling_on", True)
        door_open = self._boolean(reading, "door_open", False)

        for key, value in (
            ("excursion_duration_min", excursion_duration),
            ("cumulative_exposure_c_min", cumulative_exposure),
        ):
            if value < 0:
                raise ValueError(f"'{key}' cannot be negative")
        if not 0 <= anomaly_probability <= 1:
            raise ValueError("'anomaly_probability' must be between 0 and 1")

        score = 0
        reasons: list[str] = []

        if temperature < cfg.min_temperature_c or temperature > cfg.max_temperature_c:
            score += 35
            reasons.append("TEMPERATURE_OUT_OF_CONFIGURED_RANGE")
            distance = max(cfg.min_temperature_c - temperature,
                           temperature - cfg.max_temperature_c, 0.0)
            if distance >= cfg.severe_margin_c:
                score += 15
                reasons.append("TEMPERATURE_SEVERELY_OUT_OF_RANGE")

        if excursion_duration >= cfg.long_excursion_min:
            score += 20
            reasons.append("PROLONGED_EXCURSION")
        elif excursion_duration >= cfg.medium_excursion_min:
            score += 12
            reasons.append("EXTENDED_EXCURSION")
        elif excursion_duration >= cfg.short_excursion_min:
            score += 6
            reasons.append("EXCURSION_DURATION_ELEVATED")

        if cumulative_exposure >= cfg.critical_exposure_c_min:
            score += 15
            reasons.append("CUMULATIVE_EXPOSURE_CRITICAL")
        elif cumulative_exposure >= cfg.high_exposure_c_min:
            score += 8
            reasons.append("CUMULATIVE_EXPOSURE_ELEVATED")

        if not cooling_on:
            score += 15
            reasons.append("REFRIGERATION_NOT_RUNNING")
        if door_open:
            score += 5
            reasons.append("DOOR_OPEN")
        if temperature_rate >= cfg.rising_rate_c_per_min:
            score += 5
            reasons.append("TEMPERATURE_RISING")
        if anomaly_probability >= cfg.anomaly_probability_high:
            score += 10
            reasons.append("ML_ANOMALY_CONFIDENCE_HIGH")
        elif anomaly_probability >= cfg.anomaly_probability_watch:
            score += 5
            reasons.append("ML_ANOMALY_CONFIDENCE_ELEVATED")

        score = min(score, 100)
        if score >= 60:
            level, action = "CRITICAL", "ISOLATE_AND_ESCALATE_FOR_AUTHORISED_ASSESSMENT"
        elif score >= 40:
            level, action = "HIGH", "ISOLATE_PENDING_AUTHORISED_ASSESSMENT"
        elif score >= 20:
            level, action = "MEDIUM", "INCREASE_MONITORING_AND_INVESTIGATE"
        else:
            level, action = "LOW", "CONTINUE_ROUTINE_MONITORING"

        if not reasons:
            reasons.append("NO_CONFIGURED_RISK_TRIGGER_DETECTED")

        return RiskAssessment(
            asset_id=str(reading.get("asset_id", "UNKNOWN_ASSET")),
            batch_id=str(reading.get("batch_id", "UNKNOWN_BATCH")),
            risk_score=score,
            risk_level=level,
            recommended_action=action,
            reason_codes=tuple(reasons),
            explanation=(
                f"Risk score {score}/100 ({level}). "
                "This is a deterministic simulation assessment based on the "
                "configured thresholds and supplied telemetry."
            ),
        )
