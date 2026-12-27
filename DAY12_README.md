# ColdChain Guardian — Day 12: Recovery Planning Agent

## Goal
Generate and rank recovery options for a vulnerable batch using explicit
simulation constraints. The agent proposes a plan; it does not execute it.

## Constraints checked
- Resource availability.
- Available capacity versus batch quantity.
- Product temperature-class compatibility.
- Estimated recovery duration versus remaining delivery time.
- Resource origin and destination consistency.

## Scoring
Feasible options are ranked using:
- Estimated risk reduction: 40%.
- Deadline feasibility: 25%.
- Capacity fit: 20%.
- Operational cost: 15%.

`estimated_risk_reduction` and `estimated_cost` are supplied simulation
estimates, not measured guarantees. Lower cost gets a higher cost score.
Infeasible options are retained in the result with reasons but cannot be
selected.

## Add files
Merge `backend/agents/recovery_planning_agent.py` into your existing
`backend/agents/` folder and the Day 12 test file into `tests/`.
Do not replace existing files or folders.

## Run tests
```bash
python -m pytest -q
```
Nine Day 12 tests are included. If your existing suite has 58 passing tests,
the expected total is 67.

## Manual demonstration
```bash
python - <<'PY'
from backend.agents.recovery_planning_agent import create_recovery_plan

batch = {
    "batch_id": "BATCH-003",
    "risk_score": 82,
    "quantity": 20,
    "temperature_class": "CHILLED",
    "delivery_deadline_min": 120,
    "current_location": "WH-01",
    "delivery_location": "DL-05",
}
resources = [
    {
        "resource_id": "TR-01",
        "action": "REROUTE",
        "available_capacity": 30,
        "estimated_duration_min": 60,
        "estimated_cost": 10,
        "estimated_risk_reduction": 80,
        "compatible_temperature_classes": ["CHILLED"],
        "available": True,
        "origin": "WH-01",
        "destination": "DL-05",
    },
    {
        "resource_id": "TR-02",
        "action": "TRANSFER",
        "available_capacity": 15,
        "estimated_duration_min": 30,
        "estimated_cost": 5,
        "estimated_risk_reduction": 70,
        "compatible_temperature_classes": ["CHILLED"],
        "available": True,
        "origin": "WH-01",
        "destination": "DL-05",
    },
]
print(create_recovery_plan(batch, resources))
PY
```

## Output
- `PLAN_PROPOSED`: at least one candidate passed all supplied constraints.
- `NO_FEASIBLE_RECOVERY`: no candidate passed; manual operator planning is recommended.

Every selected option requires operator approval. This module does not modify
inventory, truck routes, cargo manifests, or batch disposition.

## Safety and scope
All capacity, route duration, compatibility, risk-reduction and cost values
are synthetic inputs supplied by the simulation. This is not a validated
pharmaceutical logistics controller. Do not use its scores to automatically
release, discard, or dispatch real pharmaceutical products.
