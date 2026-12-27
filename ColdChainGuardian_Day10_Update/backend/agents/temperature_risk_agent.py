"""Day 10: deterministic Temperature Risk Assessment Agent.

This agent converts telemetry and batch exposure history into an explainable
risk assessment. It is deliberately rule-based and works without an LLM/API.

IMPORTANT:
- Temperature limits and risk thresholds are configurable simulation inputs.
- Defaults are illustrative only, not pharmaceutical stability guidance.
- The agent never releases, discards, or certifies a real pharmaceutical batch.
  Elevated risk means isolate/hold and request authorised quality assessment.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Iterable, Mapping, Optional


class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class TemperatureProfile:
    """Configurable temperature profile for a simulated product/batch."""
    min_temp_c: float = 2.0
    max_temp_c: float = 8.0
    moderate_exposure_c_min: float = 5.0
    high_exposure_c_min: float = 20.0
    critical_exposure_c_min: float = 60.0
    moderate_duration_min: float = 5.0
    high_duration_min: float = 15.0
    critical_duration_min: float = 30.0

    def validate(self) -> None:
        if self.min_temp_c >= self.max_temp_c:
            raise ValueError("min_temp_c must be less than max_temp_c")
        values = (
            self.moderate_exposure_c_min,
            self.high_exposure_c_min,
            self.critical_exposure_c_min,
            self.moderate_duration_min,
            self.high_duration_min,
            self.critical_duration_min,
        )
        if any(value < 0 for value in values):
            raise ValueError("Exposure and duration thresholds cannot be negative")
        if not (
            self.moderate_exposure_c_min <= self.high_exposure_c_min
            <= self.critical_exposure_c_min
        ):
            raise ValueError("Exposure thresholds must be non-decreasing")
        if not (
            self.moderate_duration_min <= self.high_duration_min
            <= self.critical_duration_min
        ):
            raise ValueError("Duration thresholds must be non-decreasing")


@dataclass
class RiskAssessment:
    batch_id: str
    risk_level: str
    risk_score: float
    current_temperature_c: Optional[float]
    min_allowed_temp_c: float
    max_allowed_temp_c: float
    current_out_of_range: bool
    cumulative_exposure_c_min: float
    excursion_duration_min: float
    max_temperature_c: Optional[float]
    min_temperature_c: Optional[float]
    anomaly_probability: Optional[float]
    reasons: list[str]
    recommended_actions: list[str]
    decision: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _number(value: Any, default: Optional[float] = None) -> Optional[float]:
    if value is None:
        return default
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result


def _first_number(data: Mapping[str, Any], names: Iterable[str]) -> Optional[float]:
    for name in names:
        if name in data:
            value = _number(data[name])
            if value is not None:
                return value
    return None


def _excursion_degrees(temp_c: float, profile: TemperatureProfile) -> float:
    if temp_c < profile.min_temp_c:
        return profile.min_temp_c - temp_c
    if temp_c > profile.max_temp_c:
        return temp_c - profile.max_temp_c
    return 0.0


class TemperatureRiskAssessmentAgent:
    """Assess batch-level temperature risk using transparent deterministic rules."""

    def __init__(self, profile: Optional[TemperatureProfile] = None) -> None:
        self.profile = profile or TemperatureProfile()
        self.profile.validate()

    def assess(
        self,
        batch_id: str,
        readings: Iterable[Mapping[str, Any]],
        *,
        anomaly_probability: Optional[float] = None,
        additional_exposure_c_min: float = 0.0,
        additional_excursion_duration_min: float = 0.0,
    ) -> RiskAssessment:
        rows = list(readings)
        if additional_exposure_c_min < 0 or additional_excursion_duration_min < 0:
            raise ValueError("Exposure and duration values cannot be negative")
        if not rows and additional_exposure_c_min == 0 and additional_excursion_duration_min == 0:
            raise ValueError("At least one reading or a recorded exposure value is required")

        temperatures: list[float] = []
        calculated_exposure = 0.0
        calculated_duration = 0.0
        for row in rows:
            temp = _first_number(row, ("temperature_c", "temperature", "temp_c", "temp"))
            if temp is None:
                continue
            temperatures.append(temp)
            dt = _first_number(row, ("dt_min", "duration_min", "interval_min", "time_step_min"))
            dt = 1.0 if dt is None else max(0.0, dt)
            deviation = _excursion_degrees(temp, self.profile)
            calculated_exposure += deviation * dt
            if deviation > 0:
                calculated_duration += dt

        if not temperatures and additional_exposure_c_min == 0 and additional_excursion_duration_min == 0:
            raise ValueError("No usable temperature readings or exposure history found")

        exposure = calculated_exposure + float(additional_exposure_c_min)
        duration = calculated_duration + float(additional_excursion_duration_min)
        current_temp = temperatures[-1] if temperatures else None
        current_out = (
            _excursion_degrees(current_temp, self.profile) > 0
            if current_temp is not None else False
        )
        max_temp = max(temperatures) if temperatures else None
        min_temp = min(temperatures) if temperatures else None

        probability = None
        if anomaly_probability is not None:
            probability = float(anomaly_probability)
            if not 0.0 <= probability <= 1.0:
                raise ValueError("anomaly_probability must be between 0 and 1")

        # Transparent score: exposure and duration dominate; live out-of-range
        # and ML anomaly probability add bounded evidence, not a final decision.
        exposure_component = min(45.0, exposure / max(self.profile.critical_exposure_c_min, 1.0) * 45.0)
        duration_component = min(25.0, duration / max(self.profile.critical_duration_min, 1.0) * 25.0)
        live_component = 15.0 if current_out else 0.0
        ml_component = 15.0 * probability if probability is not None else 0.0
        score = round(min(100.0, exposure_component + duration_component + live_component + ml_component), 2)

        reasons: list[str] = []
        if current_out and current_temp is not None:
            reasons.append(
                f"Current temperature {current_temp:.2f}°C is outside the "
                f"configured {self.profile.min_temp_c:.2f}–{self.profile.max_temp_c:.2f}°C range."
            )
        if exposure > 0:
            reasons.append(f"Accumulated temperature exposure is {exposure:.2f} °C·min.")
        if duration > 0:
            reasons.append(f"Recorded excursion duration is {duration:.2f} minutes.")
        if probability is not None and probability >= 0.5:
            reasons.append(f"ML detector reports anomaly probability {probability:.2f}.")
        if not reasons:
            reasons.append("No out-of-range temperature or recorded exposure was detected.")

        p = self.profile
        if (
            exposure >= p.critical_exposure_c_min
            or duration >= p.critical_duration_min
            or (current_out and score >= 70)
        ):
            level = RiskLevel.CRITICAL
        elif (
            exposure >= p.high_exposure_c_min
            or duration >= p.high_duration_min
            or score >= 55
        ):
            level = RiskLevel.HIGH
        elif (
            exposure >= p.moderate_exposure_c_min
            or duration >= p.moderate_duration_min
            or current_out
            or (probability is not None and probability >= 0.7)
        ):
            level = RiskLevel.MODERATE
        else:
            level = RiskLevel.LOW

        if level == RiskLevel.LOW:
            decision = "CONTINUE_MONITORING"
            actions = ["Continue routine monitoring.", "Retain the batch telemetry and exposure history."]
        elif level == RiskLevel.MODERATE:
            decision = "INCREASE_MONITORING"
            actions = [
                "Increase monitoring frequency.",
                "Check refrigeration, door status, and sensor reliability.",
                "Record the event for quality review if the excursion persists.",
            ]
        else:
            decision = "HOLD_FOR_AUTHORISED_REVIEW"
            actions = [
                "Flag and segregate the potentially affected batch in the simulation.",
                "Prevent dispatch or automatic release pending authorised quality assessment.",
                "Notify the responsible cold-chain/quality operator.",
                "Preserve complete telemetry and incident evidence.",
            ]

        return RiskAssessment(
            batch_id=str(batch_id),
            risk_level=level.value,
            risk_score=score,
            current_temperature_c=current_temp,
            min_allowed_temp_c=p.min_temp_c,
            max_allowed_temp_c=p.max_temp_c,
            current_out_of_range=current_out,
            cumulative_exposure_c_min=round(exposure, 4),
            excursion_duration_min=round(duration, 4),
            max_temperature_c=max_temp,
            min_temperature_c=min_temp,
            anomaly_probability=probability,
            reasons=reasons,
            recommended_actions=actions,
            decision=decision,
        )


def assess_batch_risk(
    batch_id: str,
    readings: Iterable[Mapping[str, Any]],
    profile: Optional[TemperatureProfile] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Convenience wrapper returning a JSON-serialisable assessment."""
    return TemperatureRiskAssessmentAgent(profile).assess(
        batch_id, readings, **kwargs
    ).to_dict()
