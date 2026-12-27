# ColdChain Guardian — Day 13: Execution and Verification Agent

## Goal
Add an approval-gated simulation step after recovery planning. The agent
receives a proposed recovery plan, waits for explicit operator approval, then
simulates completion and evaluates post-action temperature telemetry.

## Safety and scope
This is software-only simulation. It does not control real trucks, refrigeration
equipment, inventory, or pharmaceutical product disposition. The 2–8°C default
range and three consecutive readings are illustrative, configurable simulation
criteria, not universal pharmaceutical stability rules. Verification here
means only that the supplied simulated readings meet the configured criteria.

## Add files
Merge `backend/agents/execution_verification_agent.py` into the existing
`backend/agents/` folder and the test file into `tests/`. Do not replace
existing folders or files.

## Run tests
```bash
python -m pytest -q
```
Ten Day 13 tests are included. If your existing suite has 67 passing tests,
the expected total is 77.

## Manual demonstration
```bash
python - <<'PY'
from backend.agents.execution_verification_agent import execute_and_verify_recovery

recovery_plan = {
    "batch_id": "BATCH-003",
    "status": "PLAN_PROPOSED",
    "selected_option": {
        "action": "REROUTE",
        "resource_id": "TR-01",
        "feasible": True,
        "requires_operator_approval": True,
    },
}

post_action_readings = [
    {"temperature_c": 7.5},
    {"temperature_c": 6.8},
    {"temperature_c": 6.2},
]

# First call without approval should return AWAITING_APPROVAL.
awaiting = execute_and_verify_recovery(
    recovery_plan, post_action_readings, approval_received=False
)
print("Before approval:", awaiting)

# Explicitly approved simulation; three consecutive in-range readings verify it.
result = execute_and_verify_recovery(
    recovery_plan, post_action_readings, approval_received=True
)
print("After approval:", result)
PY
```

## Verification outcomes
- `NOT_STARTED`: no feasible plan or approval has not been granted.
- `INSUFFICIENT_EVIDENCE`: approved simulated action has no post-action telemetry.
- `RECOVERY_PENDING`: readings are in range, but the required consecutive confirmation window is not met.
- `RECOVERY_VERIFIED`: required consecutive readings are in range.
- `RECOVERY_FAILED_OR_UNSTABLE`: one or more supplied readings are out of range.

## Integration contract
Call `ExecutionVerificationAgent.execute_and_verify(recovery_plan, readings,
approval_received=True)`. The method returns a dataclass; call `.to_dict()` for
JSON/API output. The convenience function `execute_and_verify_recovery(...)`
returns a dictionary.

The caller must supply explicit `approval_received=True`. Without it, no
simulated execution is recorded and the result is `AWAITING_APPROVAL`.
