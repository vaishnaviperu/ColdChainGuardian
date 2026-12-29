# ColdChain Guardian — Day 11: Inventory Prioritisation Agent

## Goal
Rank batches for operational attention using four explainable inputs:
- Batch risk score (0–100) or risk level.
- Minutes remaining until delivery deadline.
- Minutes remaining until expiry/simulated shelf-life deadline.
- Available quantity compared with required quantity.

## Add files
Merge `backend/agents/inventory_prioritisation_agent.py` into the existing
`backend/agents/` folder and the test file into `tests/`. Do not replace
existing folders or files.

## Run tests
```bash
python -m pytest -q
```
Eight new tests are included. If your previous 49 tests remain, expected total
is 57 passed.

## Manual demonstration
```bash
python - <<'PY'
from backend.agents.inventory_prioritisation_agent import prioritise_batches
batches = [
    {"batch_id":"BATCH-001","risk_score":82,"delivery_deadline_min":90,
     "expiry_remaining_min":8000,"available_quantity":40,"required_quantity":50,
     "warehouse_id":"WH-01"},
    {"batch_id":"BATCH-002","risk_level":"LOW","delivery_deadline_min":900,
     "expiry_remaining_min":40000,"available_quantity":100,"required_quantity":80,
     "warehouse_id":"WH-02"},
    {"batch_id":"BATCH-003","risk_level":"HIGH","delivery_deadline_min":20,
     "expiry_remaining_min":3000,"available_quantity":10,"required_quantity":10,
     "truck_id":"TR-02"},
]
for item in prioritise_batches(batches):
    print(item)
PY
```

## Input contract
Each batch requires `batch_id` or `id`, and either `risk_score` or
`risk_level` (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`).
Optional delivery minutes: `delivery_deadline_min`, `minutes_to_delivery`,
`deadline_in_min`.
Optional expiry minutes: `expiry_remaining_min`, `minutes_to_expiry`,
`shelf_life_remaining_min`.
Optional stock: `available_quantity`/`quantity_available` and
`required_quantity`/`quantity_required`.
Optional location: `location`, `warehouse_id`, or `truck_id`.
Times are minutes from current simulation time. A negative delivery deadline
means overdue and receives maximum urgency. Negative expiry or quantities are
rejected.

## Scoring
Default weights: risk 45%, delivery urgency 25%, expiry urgency 20%, and
availability 10%. Delivery urgency rises linearly within a 24-hour horizon;
expiry urgency rises linearly within a 7-day horizon. The final score is a
weighted average from 0 to 100.
- URGENT: >=75
- HIGH: >=50
- MEDIUM: >=25
- LOW: <25

## Safety boundary
This score ranks an operational queue. It is not a pharmaceutical stability
assessment or product-disposition decision. Never automatically discard,
release, or dispatch a batch based on this score. Elevated-risk batches should
be escalated for authorised quality review. Weights and horizons are simulation
assumptions and require validation for any real operational context.
