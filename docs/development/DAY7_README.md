# ColdChain Guardian — Day 7: First ML baseline

## Goal

Train and compare three baseline classifiers to predict `anomaly_label`:

- DummyClassifier: majority-class baseline.
- Logistic Regression: scaled linear baseline.
- Random Forest: nonlinear tree ensemble.

The winning model is selected using validation macro-F1. The test set is used
only once after selection.

## 1. Copy files

Extract the ZIP into the existing project root and merge folders. It adds:

- `backend/analytics/day7_train_baseline.py`
- `tests/test_day7_baseline.py`
- `DAY7_README.md`

It does not overwrite Days 1–6.

## 2. Install dependencies

Activate the existing `.venv`, then run:

```bash
pip install scikit-learn joblib matplotlib
```

If your project tracks dependencies in `requirements.txt`, add these packages
there as well (or run `pip freeze` only if you intentionally maintain a fully
pinned environment).

## 3. Confirm Day 6 output exists

```bash
ls outputs/day6/day6_dataset_with_splits.csv
```

If it does not exist, complete Day 6 first:

```bash
python -m backend.analytics.day6_analysis
```

## 4. Train models

```bash
python -m backend.analytics.day7_train_baseline
```

The model and reports are saved under `outputs/day7/`:

- `day7_baseline_model.joblib`
- `day7_metrics.json`
- `day7_validation_model_comparison.csv`
- `day7_test_classification_report.csv`
- `day7_test_confusion_matrix.csv`
- `day7_test_confusion_matrix.png`
- `day7_test_predictions.csv`

## 5. Run tests

```bash
python -m pytest -q
```

There are 3 new tests. If all Day 1–6 tests remain, expect 25 passing tests.

## 6. Git

```bash
git add backend/analytics/day7_train_baseline.py tests/test_day7_baseline.py DAY7_README.md
git commit -m "train baseline cold-chain anomaly classifiers"
git push
```

## Feature and label discipline

The model uses only these seven input features:

- temperature_c
- ambient_temperature_c
- cooling_on
- door_open
- temperature_rate_c_per_min
- rolling_mean_3
- rolling_std_3

The following are deliberately excluded from model inputs because they are
targets or metadata: `anomaly_label`, `excursion_label`, `scenario_label`,
`outside_illustrative_range`, `episode_id`, `asset_id`, and `sample_id`.

## Interpretation cautions

This is a synthetic proof-of-concept benchmark. The synthetic generator
creates six scenario episodes, and splitting time blocks reduces adjacent-row
leakage but does not provide independent sites, devices, or fault episodes.
High scores must not be presented as real-world performance. In Day 8 we
should improve validation by generating multiple independent episodes per
scenario and testing on held-out episodes.

The model predicts whether a generated sample belongs to a non-normal
scenario. It does not diagnose the exact fault, establish product damage,
predict potency, or determine whether a pharmaceutical batch can be released.
