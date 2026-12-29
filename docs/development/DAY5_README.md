# ColdChain Guardian — Day 5: Synthetic telemetry dataset

## What this adds

Day 5 creates a reproducible labelled dataset for the upcoming ML monitoring
and risk-assessment agents.

Six simulated operating scenarios are generated:

1. `normal`
2. `gradual_excursion`
3. `sudden_excursion`
4. `sensor_anomaly`
5. `refrigeration_failure`
6. `door_open`

Each row contains temperature, ambient temperature, cooling state, door state,
temperature rate, rolling statistics, and labels.

**Important:** This is synthetic educational data. The 2–8°C defaults are
illustrative configuration values, not a validated pharmaceutical standard.
An excursion label indicates a simulated reading outside the configured
bounds; it does not establish product damage, potency loss, or disposition.

## 1. Copy the files

Extract the ZIP into the existing project root, merging folders. It adds:

- `backend/analytics/__init__.py`
- `backend/analytics/day5_dataset.py`
- `tests/test_day5_dataset.py`

It does not overwrite your Day 1–4 simulation files.

## 2. Generate the dataset

From the project root, with your virtual environment activated:

```bash
python -m backend.analytics.day5_dataset
```

Default output:

```text
outputs/day5_synthetic_dataset.csv
```

Default size: 1,440 rows (240 per scenario). To generate a larger dataset:

```bash
python -m backend.analytics.day5_dataset --samples-per-scenario 1000 --seed 42
```

To change the illustrative temperature bounds:

```bash
python -m backend.analytics.day5_dataset --min-temp 2 --max-temp 8
```

## 3. Run tests

```bash
python -m pytest -q
```

Four new tests are included. If the Day 1–4 tests are still present, the
cumulative count should be 19 passing tests.

## 4. Optional: label the latest simulator truck sensor log

If your existing output file is named `sensor_readings.csv` and contains a
temperature column named `temperature_c`, you can use:

```bash
python -c "from backend.analytics.day5_dataset import build_dataset_from_logs; build_dataset_from_logs('outputs/sensor_readings.csv', 'outputs/day5_observed_excursions.csv')"
```

If your logger uses a different filename or temperature column, inspect the
CSV header first and adjust the input path or column mapping. This optional
function labels threshold excursions only; it does not infer the fault cause.

## 5. Verify

The command should report six scenarios and 1,440 rows with the default
settings. Open the CSV and confirm the `scenario_label`, `anomaly_label`, and
`excursion_label` columns are populated.

## Git

```bash
git add backend/analytics tests/test_day5_dataset.py DAY5_README.md
git commit -m "add synthetic cold-chain telemetry dataset"
git push
```

## Day 5 completion criteria

- [ ] Dataset generation runs without a Gemini API key.
- [ ] Six scenarios are represented.
- [ ] Labels are reproducible with the same seed.
- [ ] Dataset is saved under `outputs/`.
- [ ] Full test suite passes.

Next: Day 6 will perform data exploration, feature checks, and prepare a
leakage-safe train/validation/test split before fitting the first baseline ML
model.
