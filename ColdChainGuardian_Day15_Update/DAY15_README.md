# ColdChain Guardian — Day 15: Real Agent Integration

## Objective
Connect the actual Day 10–13 agent implementations to the Day 14 workflow.
No mock agent callables are used by the integration tests.

## Files added
- `backend/orchestration/agent_adapters.py`
- `tests/test_day15_real_agent_integration.py`

The module imports the existing files:
- `backend/agents/temperature_risk_agent.py`
- `backend/agents/inventory_prioritisation_agent.py`
- `backend/agents/recovery_planning_agent.py`
- `backend/agents/execution_verification_agent.py`
and uses the existing `backend/orchestration/cold_chain_workflow.py`.

The separately uploaded `risk_assessment_agent.py` has a different single-snapshot API and is not used here. Day 15 uses the Day 10 `TemperatureRiskAssessmentAgent` because it accepts a batch ID, a sequence of temperature readings and accumulated exposure context.

## Add files
Merge `backend/orchestration/agent_adapters.py` into your repository and copy
`tests/test_day15_real_agent_integration.py` into `tests/`.

## Run tests
```bash
python -m pytest -q
```
Four Day 15 tests are included. If the previous suite had 84 passing tests,
the expected total is 88.

## Run an end-to-end demo
```bash
python - <<'PY'
from backend.orchestration.agent_adapters import run_real_agent_workflow

batch_context = {
    "quantity": 20,
    "temperature_class": "CHILLED",
    "delivery_deadline_min": 120,
    "current_location": "WH-01",
    "delivery_location": "DL-05",
    "available_quantity": 20,
    "required_quantity": 20,
    "expiry_remaining_min": 3000,
}

sensor_readings = [
    {"temperature_c": 10.0, "dt_min": 2},
    {"temperature_c": 9.5, "dt_min": 2},
    {"temperature_c": 8.5, "dt_min": 2},
]

recovery_options = [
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

post_action_readings = [
    {"temperature_c": 7.5},
    {"temperature_c": 6.8},
    {"temperature_c": 6.2},
]

result = run_real_agent_workflow(
    batch_id="BATCH-D15",
    batch_context=batch_context,
    sensor_readings=sensor_readings,
    recovery_options=recovery_options,
    approval_received=True,
    post_action_readings=post_action_readings,
)

for stage in (
    "risk_assessment",
    "prioritisation",
    "recovery_plan",
    "execution_verification",
):
    print(f"\n{stage.upper()}:")
    print(result[stage])

print("\nWORKFLOW STATUS:", result["workflow_status"])
PY
```

## Input contract
`batch_context` must include the batch quantity, temperature class, delivery
deadline, current location and delivery destination for meaningful recovery
planning. Include inventory availability/required quantity and expiry horizon
when known. `recovery_options` must use the Day 12 resource schema. Sensor
readings must include `temperature_c`; optional `dt_min` controls exposure
calculation.

## Expected sample outcome
The sample uses illustrative data. TR-01 has sufficient capacity and passes
the provided constraints; TR-02 is rejected for insufficient capacity. With
explicit operator approval and three post-action readings inside the
illustrative 2–8°C band, the expected workflow status is `RECOVERY_VERIFIED`.

## Safety
All execution remains simulated. The operator approval flag must be explicit.
The temperature band, risk scoring and recovery estimates are configurable
simulation inputs, not validated pharmaceutical stability rules. No real
dispatch, transfer, release or discard is performed.
