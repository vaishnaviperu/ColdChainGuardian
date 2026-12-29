# ColdChain Guardian — Day 6: EDA and ML data preparation

## Goal

Explore the Day 5 synthetic telemetry, inspect data quality and prepare
train/validation/test files for the first baseline ML model.

## 1. Copy files

Extract this ZIP into your existing project root and merge folders. It adds:

- `backend/analytics/day6_analysis.py`
- `tests/test_day6_analysis.py`
- `DAY6_README.md`

No Day 1–5 source files are overwritten.

## 2. Install chart dependency

The analysis tables work with the existing NumPy and Pandas dependencies.
For the two PNG charts, install Matplotlib:

```bash
pip install matplotlib
```

## 3. Run analysis

From the project root:

```bash
python -m backend.analytics.day6_analysis
```

Input:
`outputs/day5_synthetic_dataset.csv`

Output folder:
`outputs/day6/`

Expected outputs:

- `day6_data_quality.csv`
- `day6_feature_summary.csv`
- `day6_scenario_summary.csv`
- `day6_correlation_matrix.csv`
- `day6_dataset_with_splits.csv`
- `day6_split_summary.csv`
- `day6_temperature_traces.png` (when Matplotlib is installed)
- `day6_temperature_boxplot.png` (when Matplotlib is installed)

## 4. Important split strategy

The Day 5 generator produces ordered time-series samples. A random row-level
split could put adjacent observations from the same simulated episode into
both training and test data, inflating evaluation scores.

Day 6 therefore groups contiguous 30-minute blocks and assigns whole blocks
to one split. Each scenario is split independently so all six scenario types
are represented in train, validation and test. Use this split file for the
first baseline model rather than randomly splitting individual rows.

This is a practical leakage-reduction step, not a substitute for testing on
independent real-world sites, devices, or time periods.

## 5. Run tests

```bash
python -m pytest -q
```

There are 3 new tests. If all Day 1–5 tests remain, expect 22 passing tests.

## 6. Git

```bash
git add backend/analytics/day6_analysis.py tests/test_day6_analysis.py DAY6_README.md
git commit -m "add telemetry EDA and grouped dataset splits"
git push
```

## Interpretation cautions

- The 2–8°C band is an illustrative configuration used by this synthetic
  project, not validated product-specific guidance.
- `anomaly_label` marks generated non-normal scenarios. It is not a clinical,
  regulatory, or confirmed equipment-fault diagnosis.
- Keep labels such as `scenario_label`, `anomaly_label`, `excursion_label`,
  `outside_illustrative_range`, and identifiers out of the ML input features.
  They are targets or metadata and would leak the answer.
- The first model should predict one clearly defined target at a time. Day 7
  will train and evaluate a baseline classifier using `anomaly_label`, with
  `excursion_label` treated as a separate target for later work.
