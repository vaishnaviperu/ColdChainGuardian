"""Day 13: approved recovery execution simulation and verification.

This module simulates execution of an already-approved recovery plan and
checks supplied post-action telemetry. It does not control real vehicles,
refrigeration equipment, inventory, or pharmaceutical disposition.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping, Optional


@dataclass(frozen=True)
class VerificationProfile:
    min_temp_c: float = 2.0
    max_temp_c: float = 8.0
    required_consecutive_in_range: int = 3

    def validate(self) -> None:
        if self.min_temp_c >= self.max_temp_c:
            raise ValueError("min_temp_c must be less than max_temp_c")
        if self.required_consecutive_in_range < 1:
            raise ValueError("required_consecutive_in_range must be at least 1")


@dataclass
class ExecutionVerificationResult:
    batch_id: str
    execution_status: str
    verification_status: str
    action: Optional[str]
    resource_id: Optional[str]
    approval_required: bool
    approval_received: bool
    readings_received: int
    in_range_readings: int
    consecutive_in_range_readings: int
    latest_temperature_c: Optional[float]
    min_allowed_temp_c: float
    max_allowed_temp_c: float
    reasons: list[str]
    next_action: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ExecutionVerificationAgent:
    """Gate execution on approval, then verify supplied simulated telemetry."""

    def __init__(self, profile: Optional[VerificationProfile] = None) -> None:
        self.profile = profile or VerificationProfile()
        self.profile.validate()

    def execute_and_verify(
        self,
        recovery_plan: Mapping[str, Any],
        post_action_readings: Iterable[Mapping[str, Any]],
        *,
        approval_received: bool = False,
    ) -> ExecutionVerificationResult:
        batch_id = str(recovery_plan.get("batch_id", "")).strip()
        if not batch_id:
            raise ValueError("Recovery plan must contain a batch_id")

        selected = recovery_plan.get("selected_option")
        if recovery_plan.get("status") != "PLAN_PROPOSED" or not isinstance(selected, Mapping):
            return ExecutionVerificationResult(
                batch_id=batch_id,
                execution_status="NOT_EXECUTED",
                verification_status="NOT_STARTED",
                action=None,
                resource_id=None,
                approval_required=True,
                approval_received=bool(approval_received),
                readings_received=0,
                in_range_readings=0,
                consecutive_in_range_readings=0,
                latest_temperature_c=None,
                min_allowed_temp_c=self.profile.min_temp_c,
                max_allowed_temp_c=self.profile.max_temp_c,
                reasons=["No feasible proposed recovery option is available."],
                next_action="ESCALATE_FOR_MANUAL_RECOVERY_PLANNING",
            )

        if not bool(selected.get("feasible", False)):
            raise ValueError("Selected recovery option is not marked feasible")

        action = str(selected.get("action", "UNSPECIFIED"))
        resource_id = selected.get("resource_id")
        if not approval_received:
            return ExecutionVerificationResult(
                batch_id=batch_id,
                execution_status="AWAITING_APPROVAL",
                verification_status="NOT_STARTED",
                action=action,
                resource_id=str(resource_id) if resource_id is not None else None,
                approval_required=True,
                approval_received=False,
                readings_received=0,
                in_range_readings=0,
                consecutive_in_range_readings=0,
                latest_temperature_c=None,
                min_allowed_temp_c=self.profile.min_temp_c,
                max_allowed_temp_c=self.profile.max_temp_c,
                reasons=["Operator approval is required; no simulated execution was performed."],
                next_action="REQUEST_OPERATOR_APPROVAL",
            )

        readings = list(post_action_readings)
        if not readings:
            return ExecutionVerificationResult(
                batch_id=batch_id,
                execution_status="SIMULATED_EXECUTION_COMPLETED",
                verification_status="INSUFFICIENT_EVIDENCE",
                action=action,
                resource_id=str(resource_id) if resource_id is not None else None,
                approval_required=True,
                approval_received=True,
                readings_received=0,
                in_range_readings=0,
                consecutive_in_range_readings=0,
                latest_temperature_c=None,
                min_allowed_temp_c=self.profile.min_temp_c,
                max_allowed_temp_c=self.profile.max_temp_c,
                reasons=["Action was simulated as completed, but no post-action telemetry was supplied."],
                next_action="COLLECT_POST_ACTION_TEMPERATURE_READINGS",
            )

        temps: list[float] = []
        for row in readings:
            value = row.get("temperature_c", row.get("temperature", row.get("temp_c")))
            if value is None:
                raise ValueError("Each post-action reading must contain temperature_c")
            try:
                temps.append(float(value))
            except (TypeError, ValueError):
                raise ValueError("Temperature readings must be numeric")

        in_range = [
            self.profile.min_temp_c <= temp <= self.profile.max_temp_c
            for temp in temps
        ]
        consecutive = 0
        for ok in reversed(in_range):
            if not ok:
                break
            consecutive += 1

        if consecutive >= self.profile.required_consecutive_in_range:
            status = "RECOVERY_VERIFIED"
            next_action = "CONTINUE_MONITORING_AND_RECORD_RECOVERY"
            reasons = [
                f"Latest {consecutive} consecutive readings are within the configured range.",
                "Recovery verification criteria were met for this simulation.",
            ]
        elif all(in_range):
            status = "RECOVERY_PENDING"
            next_action = "CONTINUE_MONITORING_UNTIL_CONFIRMATION_WINDOW_MET"
            reasons = [
                f"All {len(temps)} readings are in range, but only {consecutive} consecutive readings "
                f"were supplied; {self.profile.required_consecutive_in_range} are required."
            ]
        else:
            status = "RECOVERY_FAILED_OR_UNSTABLE"
            next_action = "ESCALATE_AND_REPLAN_RECOVERY"
            reasons = [
                f"Only {sum(in_range)} of {len(temps)} readings are within the configured range.",
                "Do not treat this recovery attempt as verified.",
            ]

        return ExecutionVerificationResult(
            batch_id=batch_id,
            execution_status="SIMULATED_EXECUTION_COMPLETED",
            verification_status=status,
            action=action,
            resource_id=str(resource_id) if resource_id is not None else None,
            approval_required=True,
            approval_received=True,
            readings_received=len(temps),
            in_range_readings=sum(in_range),
            consecutive_in_range_readings=consecutive,
            latest_temperature_c=temps[-1],
            min_allowed_temp_c=self.profile.min_temp_c,
            max_allowed_temp_c=self.profile.max_temp_c,
            reasons=reasons,
            next_action=next_action,
        )


def execute_and_verify_recovery(
    recovery_plan: Mapping[str, Any],
    post_action_readings: Iterable[Mapping[str, Any]],
    *,
    approval_received: bool = False,
    profile: Optional[VerificationProfile] = None,
) -> dict[str, Any]:
    """Convenience wrapper returning a JSON-serialisable result."""
    return ExecutionVerificationAgent(profile).execute_and_verify(
        recovery_plan, post_action_readings, approval_received=approval_received
    ).to_dict()
