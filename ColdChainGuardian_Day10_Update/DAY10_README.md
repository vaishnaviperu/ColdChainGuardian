# ColdChain Guardian — Day 10
## Temperature Risk Assessment Agent

### Goal
Turn individual sensor readings and accumulated batch exposure into an
explainable batch-level risk assessment. This is the first decision-oriented
agent in the project. It runs locally and does not require Gemini or another
LLM API.

### What it does
- Accepts a batch ID and a sequence of temperature readings.
- Supports the Day 8/Day 9 telemetry column `temperature_c` and common aliases.
- Calculates cumulative out-of-range exposure in °C·minutes.
- Calculates duration spent outside the configured range.
- Uses the latest reading to determine whether the batch is currently out of range.
- Optionally accepts an ML anomaly probability as supporting evidence.
- Returns risk level, numeric score, reasons, decision label, and recommended actions.
- Supports configurable temperature profiles and risk thresholds.

### Important safety boundary
The default 2–8°C range and all risk thresholds are illustrative simulation
settings only. They are not universal pharmaceutical storage requirements or
stability limits. Configure profiles for the simulated product. An elevated
risk assessment means hold/segregate in the simulation and request authorised
quality review; it must not automatically release, discard, or certify a real
batch. This project is not validated regulatory software.

### Add files
Merge the extracted `backend/agents/` and `tests/` folders into the existing
repository. Do not replace existing project folders.

### Run tests
```bash
python -m pytest -q
```
Nine new tests are included. If the previous 33 tests remain, expected total:
42 passed.

### Quick manual test
Run from the repository root:
```bash
python - <<'PY'
from backend.agents.temperature_risk_agent import assess_batch_risk

result = assess_batch_risk(
    "BATCH-DEMO-01",
    [
        {"temperature_c": 5.0, "dt_min": 1},
        {"temperature_c": 5.5, "dt_min": 1},
        {"temperature_c": 10.0, "dt_min": 5},
    ],
    anomaly_probability=0.82,
)
print(result)
PY
```

### Integration contract
`TemperatureRiskAssessmentAgent.assess(batch_id, readings, ...)` returns a
`RiskAssessment` dataclass. Call `.to_dict()` for JSON/API output.

Each reading can contain:
- `temperature_c` (or `temperature`, `temp_c`, `temp`)
- optional `dt_min` (or `duration_min`, `interval_min`, `time_step_min`)

Optional keyword arguments:
- `anomaly_probability`: float from 0 to 1
- `additional_exposure_c_min`: exposure already accumulated by the simulator
- `additional_excursion_duration_min`: excursion duration already accumulated

If the simulator already maintains cumulative exposure, pass it using
`additional_exposure_c_min` and pass only the current/new readings to avoid
double-counting historical exposure.

### Output decisions
- `CONTINUE_MONITORING`: low risk
- `INCREASE_MONITORING`: moderate risk
- `HOLD_FOR_AUTHORISED_REVIEW`: high or critical risk

These are simulation workflow recommendations, not product disposition decisions.
