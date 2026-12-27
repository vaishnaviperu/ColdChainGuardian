"""Explainable inventory prioritisation agent for the ColdChain Guardian simulation."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping, Optional

@dataclass(frozen=True)
class PriorityWeights:
    risk: float = 0.45
    delivery: float = 0.25
    expiry: float = 0.20
    availability: float = 0.10
    def validate(self):
        values = (self.risk, self.delivery, self.expiry, self.availability)
        if any(v < 0 for v in values) or sum(values) <= 0:
            raise ValueError("Weights must be non-negative and at least one must be positive")

@dataclass
class BatchPriority:
    batch_id: str
    priority_rank: int
    priority_score: float
    priority_band: str
    risk_score: float
    delivery_urgency_score: float
    expiry_urgency_score: float
    availability_score: float
    delivery_deadline_min: Optional[float]
    expiry_remaining_min: Optional[float]
    available_quantity: Optional[float]
    required_quantity: Optional[float]
    location: Optional[str]
    reasons: list[str]
    recommended_action: str
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

def _num(data: Mapping[str, Any], names: tuple[str, ...]) -> Optional[float]:
    for name in names:
        if name in data and data[name] is not None:
            try:
                return float(data[name])
            except (TypeError, ValueError):
                raise ValueError(f"{name} must be numeric when provided")
    return None

def _clamp(x: float) -> float:
    return max(0.0, min(100.0, x))

def _urgency(minutes: Optional[float], horizon: float) -> float:
    if minutes is None:
        return 0.0
    if minutes < 0:
        return 100.0
    return _clamp(100.0 * (1.0 - minutes / horizon))

class InventoryPrioritisationAgent:
    """Rank batches by risk, delivery urgency, expiry urgency and stock availability."""
    def __init__(self, weights: Optional[PriorityWeights] = None,
                 delivery_horizon_min: float = 1440,
                 expiry_horizon_min: float = 10080):
        self.weights = weights or PriorityWeights()
        self.weights.validate()
        if delivery_horizon_min <= 0 or expiry_horizon_min <= 0:
            raise ValueError("Urgency horizons must be positive")
        self.delivery_horizon_min = float(delivery_horizon_min)
        self.expiry_horizon_min = float(expiry_horizon_min)

    def assess_batch(self, batch: Mapping[str, Any]) -> BatchPriority:
        batch_id = str(batch.get("batch_id", batch.get("id", ""))).strip()
        if not batch_id:
            raise ValueError("Each batch must have a non-empty batch_id or id")
        risk = _num(batch, ("risk_score",))
        if risk is None:
            level = str(batch.get("risk_level", "LOW")).upper()
            risk = {"LOW": 10, "MODERATE": 40, "HIGH": 70, "CRITICAL": 100}.get(level)
            if risk is None:
                raise ValueError(f"Unsupported risk_level: {level}")
        if not 0 <= risk <= 100:
            raise ValueError("risk_score must be between 0 and 100")

        deadline = _num(batch, ("delivery_deadline_min", "minutes_to_delivery", "deadline_in_min"))
        expiry = _num(batch, ("expiry_remaining_min", "minutes_to_expiry", "shelf_life_remaining_min"))
        available = _num(batch, ("available_quantity", "quantity_available"))
        required = _num(batch, ("required_quantity", "quantity_required"))
        for name, value in (("delivery deadline", deadline), ("expiry remaining", expiry),
                            ("available quantity", available), ("required quantity", required)):
            if value is not None and value < 0 and name != "delivery deadline":
                raise ValueError(f"{name} cannot be negative")

        delivery_score = _urgency(deadline, self.delivery_horizon_min)
        expiry_score = _urgency(expiry, self.expiry_horizon_min)
        if available is None or required is None:
            availability_score = 50.0
        elif required == 0:
            availability_score = 100.0
        else:
            availability_score = _clamp(100 * min(1.0, available / required))

        w = self.weights
        denom = w.risk + w.delivery + w.expiry + w.availability
        score = round(_clamp((risk*w.risk + delivery_score*w.delivery +
                              expiry_score*w.expiry + availability_score*w.availability) / denom), 2)
        band = "URGENT" if score >= 75 else "HIGH" if score >= 50 else "MEDIUM" if score >= 25 else "LOW"
        reasons = []
        if risk >= 70: reasons.append(f"Elevated batch risk score: {risk:.1f}/100.")
        elif risk >= 40: reasons.append(f"Moderate batch risk score: {risk:.1f}/100.")
        if deadline is not None and delivery_score >= 50:
            reasons.append(f"Delivery deadline is approaching ({deadline:.1f} minutes).")
        if expiry is not None and expiry_score >= 50:
            reasons.append(f"Expiry/shelf-life horizon is short ({expiry:.1f} minutes remaining).")
        if available is not None and required is not None and available < required:
            reasons.append(f"Availability shortfall: {required-available:g} units below required quantity.")
        if not reasons: reasons.append("No strong urgency signal; retain in routine inventory queue.")
        action = {
            "URGENT": "PRIORITISE_FOR_IMMEDIATE_OPERATOR_REVIEW",
            "HIGH": "QUEUE_FOR_EARLY_RECOVERY_PLANNING",
            "MEDIUM": "MONITOR_AND_REASSESS",
            "LOW": "RETAIN_IN_ROUTINE_QUEUE",
        }[band]
        location = batch.get("location", batch.get("warehouse_id", batch.get("truck_id")))
        return BatchPriority(
            batch_id, 0, score, band, round(risk, 2), round(delivery_score, 2),
            round(expiry_score, 2), round(availability_score, 2), deadline, expiry,
            available, required, str(location) if location is not None else None,
            reasons, action
        )

    def prioritise(self, batches: Iterable[Mapping[str, Any]]) -> list[BatchPriority]:
        results = [self.assess_batch(batch) for batch in batches]
        results.sort(key=lambda x: (-x.priority_score, -x.risk_score,
                                    x.delivery_deadline_min if x.delivery_deadline_min is not None else float("inf"),
                                    x.batch_id))
        for rank, item in enumerate(results, 1):
            item.priority_rank = rank
        return results

def prioritise_batches(batches: Iterable[Mapping[str, Any]],
                       weights: Optional[PriorityWeights] = None) -> list[dict[str, Any]]:
    return [item.to_dict() for item in InventoryPrioritisationAgent(weights).prioritise(batches)]
