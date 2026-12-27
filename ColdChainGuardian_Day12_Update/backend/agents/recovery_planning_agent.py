"""Day 12: constraint-aware recovery planning for ColdChain Guardian.

This agent proposes and ranks recovery options. It does NOT execute transfers,
reroute vehicles, change inventory ownership, or release/discard batches.
All route, capacity, compatibility and availability values are simulation inputs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping, Optional


@dataclass(frozen=True)
class RecoveryWeights:
    risk_reduction: float = 0.40
    deadline_feasibility: float = 0.25
    capacity_fit: float = 0.20
    operational_cost: float = 0.15

    def validate(self) -> None:
        values = (
            self.risk_reduction, self.deadline_feasibility,
            self.capacity_fit, self.operational_cost,
        )
        if any(v < 0 for v in values) or sum(values) <= 0:
            raise ValueError("Recovery weights must be non-negative and not all zero")


@dataclass
class RecoveryOption:
    batch_id: str
    option_id: str
    action: str
    feasible: bool
    score: float
    estimated_duration_min: float
    estimated_cost: float
    capacity_fit_score: float
    risk_reduction_score: float
    deadline_feasibility_score: float
    resource_id: Optional[str]
    destination: Optional[str]
    reasons: list[str]
    requires_operator_approval: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RecoveryPlan:
    batch_id: str
    status: str
    selected_option: Optional[RecoveryOption]
    alternatives: list[RecoveryOption]
    explanation: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "batch_id": self.batch_id,
            "status": self.status,
            "selected_option": self.selected_option.to_dict() if self.selected_option else None,
            "alternatives": [x.to_dict() for x in self.alternatives],
            "explanation": self.explanation,
        }


def _num(item: Mapping[str, Any], key: str, default: Optional[float] = None) -> Optional[float]:
    value = item.get(key, default)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{key} must be numeric")


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


class RecoveryPlanningAgent:
    """Generate feasible, explainable recovery options from supplied candidates."""

    def __init__(self, weights: Optional[RecoveryWeights] = None) -> None:
        self.weights = weights or RecoveryWeights()
        self.weights.validate()

    def plan(
        self,
        batch: Mapping[str, Any],
        resources: Iterable[Mapping[str, Any]],
        *,
        current_location: Optional[str] = None,
    ) -> RecoveryPlan:
        batch_id = str(batch.get("batch_id", batch.get("id", ""))).strip()
        if not batch_id:
            raise ValueError("Batch must have a non-empty batch_id or id")

        risk_score = _num(batch, "risk_score", 0.0)
        if not 0 <= risk_score <= 100:
            raise ValueError("risk_score must be between 0 and 100")
        quantity = _num(batch, "quantity", 0.0)
        if quantity is None or quantity < 0:
            raise ValueError("quantity cannot be negative")
        product_type = str(batch.get("temperature_class", batch.get("product_type", "CHILLED"))).upper()
        deadline = _num(batch, "delivery_deadline_min")
        target = batch.get("delivery_location", batch.get("destination"))
        origin = current_location or batch.get("current_location", batch.get("location"))

        options: list[RecoveryOption] = []
        for index, resource in enumerate(resources, start=1):
            resource_id = str(resource.get("resource_id", resource.get("truck_id", resource.get("warehouse_id", f"RESOURCE-{index}"))))
            action = str(resource.get("action", "TRANSFER_OR_REROUTE")).upper()
            capacity = _num(resource, "available_capacity", _num(resource, "capacity", None))
            duration = _num(resource, "estimated_duration_min", None)
            cost = _num(resource, "estimated_cost", 0.0)
            compatible = resource.get("compatible_temperature_classes", resource.get("compatible_products"))
            available = bool(resource.get("available", True))
            destination = resource.get("destination", target)
            reasons: list[str] = []
            feasible = True

            if not available:
                feasible = False
                reasons.append("Resource is not available.")
            if capacity is None:
                feasible = False
                reasons.append("Resource capacity was not supplied.")
            elif capacity < quantity:
                feasible = False
                reasons.append(f"Insufficient capacity: {capacity:g} available for {quantity:g} required.")
            if duration is None or duration < 0:
                feasible = False
                reasons.append("A valid non-negative estimated duration is required.")
                duration = 0.0 if duration is None else max(0.0, duration)
            if cost is None or cost < 0:
                feasible = False
                reasons.append("Estimated cost must be non-negative.")
                cost = 0.0 if cost is None else max(0.0, cost)
            if compatible is not None:
                compatible_set = {str(x).upper() for x in compatible}
                if product_type not in compatible_set:
                    feasible = False
                    reasons.append(f"Resource is not compatible with temperature class {product_type}.")
            if deadline is not None and duration > deadline:
                feasible = False
                reasons.append(
                    f"Estimated duration ({duration:g} min) exceeds delivery time remaining ({deadline:g} min)."
                )
            if origin and resource.get("origin") and str(resource["origin"]) != str(origin):
                feasible = False
                reasons.append("Resource origin does not match the batch's current location.")
            if target and destination and str(destination) != str(target):
                feasible = False
                reasons.append("Candidate destination does not match the batch delivery destination.")

            if feasible:
                reasons.append("Capacity, availability, compatibility and deadline checks passed.")
            # Scores are only meaningful for feasible candidates. Risk reduction
            # is an input estimate from the planner, not a measured guarantee.
            risk_reduction = _num(resource, "estimated_risk_reduction", 0.0)
            if risk_reduction is None or not 0 <= risk_reduction <= 100:
                raise ValueError("estimated_risk_reduction must be between 0 and 100")
            if deadline is None:
                deadline_score = 100.0
            elif deadline <= 0:
                deadline_score = 0.0
            else:
                deadline_score = _clamp(100.0 * (1.0 - duration / deadline))
            capacity_score = 100.0 if capacity is not None and capacity >= quantity else 0.0
            cost_score = 100.0 / (1.0 + max(cost, 0.0))
            w = self.weights
            denominator = w.risk_reduction + w.deadline_feasibility + w.capacity_fit + w.operational_cost
            score = (
                risk_reduction * w.risk_reduction
                + deadline_score * w.deadline_feasibility
                + capacity_score * w.capacity_fit
                + cost_score * w.operational_cost
            ) / denominator
            options.append(RecoveryOption(
                batch_id=batch_id,
                option_id=str(resource.get("option_id", resource_id)),
                action=action,
                feasible=feasible,
                score=round(_clamp(score), 2) if feasible else 0.0,
                estimated_duration_min=round(duration, 2),
                estimated_cost=round(cost, 2),
                capacity_fit_score=round(capacity_score, 2),
                risk_reduction_score=round(risk_reduction, 2),
                deadline_feasibility_score=round(deadline_score, 2),
                resource_id=resource_id,
                destination=str(destination) if destination is not None else None,
                reasons=reasons,
                requires_operator_approval=True,
            ))

        feasible_options = sorted(
            (x for x in options if x.feasible),
            key=lambda x: (-x.score, x.estimated_duration_min, x.estimated_cost, x.option_id),
        )
        infeasible_options = [x for x in options if not x.feasible]
        if feasible_options:
            selected = feasible_options[0]
            status = "PLAN_PROPOSED"
            explanation = [
                f"Selected {selected.option_id} with score {selected.score:.2f}.",
                "The selected option passed the supplied simulation constraints.",
                "Operator approval is required before any simulated execution.",
            ]
            alternatives = feasible_options[1:] + infeasible_options
        else:
            selected = None
            status = "NO_FEASIBLE_RECOVERY"
            explanation = [
                "No candidate passed all supplied constraints.",
                "Escalate to an operator for manual recovery planning.",
                "Do not dispatch, transfer, release or discard the batch automatically.",
            ]
            alternatives = options
        return RecoveryPlan(batch_id, status, selected, alternatives, explanation)


def create_recovery_plan(
    batch: Mapping[str, Any],
    resources: Iterable[Mapping[str, Any]],
    **kwargs: Any,
) -> dict[str, Any]:
    return RecoveryPlanningAgent().plan(batch, resources, **kwargs).to_dict()
