# ColdChain Guardian — Day 8: Robust multi-episode data and point detection

## Why Day 8 exists

Day 7 reached perfect scores on the first synthetic benchmark. That result is
not evidence of real-world performance: the original split allowed blocks
from the same generated episode to appear in multiple splits.

Day 8 creates multiple independent randomized episodes per scenario and
assigns complete episodes to train, validation, or test.

It also separates three concepts:

- `scenario_label`: the simulated scenario type.
- `episode_anomaly_label`: whether an entire episode was generated as non-normal.
- `point_anomaly_label`: whether an individual reading is outside configured
  temperature bounds or is an injected sensor spike.
- `excursion_label`: whether the temperature reading itself is outside the
  configured illustrative limits.

## 1. Copy files

Extract this ZIP into the existing project root and merge folders. It adds:

- `backend/analytics/day8_robust_dataset.py`
- `backend/analytics/day8_train_point_detector.py`
- `tests/test_day8_robust_ml.py`
- `DAY8_README.md`

No Day 1–7 source files are overwritten.

## 2. Dependencies

With `.venv` activated:

```bash
pip install numpy pandas scikit-learn joblib matplotlib
```

## 3. Generate the multi-episode dataset

```bash
python -m backend.analytics.day8_robust_dataset
```

Defaults:
- 6 scenarios
- 12 independent episodes per scenario
- 120 readings per episode
- 72 episodes and 8,640 rows total

Generated files:
- `outputs/day8_robust_dataset.csv`
- `outputs/day8_episode_split_dataset.csv`

The default episode split is approximately 70% train, 15% validation, and
15% test per scenario (8/2/2 episodes for 12 episodes).

## 4. Train the point-level detector

```bash
python -m backend.analytics.day8_train_point_detector
```

Output folder: `outputs/day8_model/`

Files:
- `day8_point_anomaly_model.joblib`
- `day8_metrics.json`
- `day8_validation_comparison.csv`
- `day8_test_classification_report.csv`
- `day8_test_confusion_matrix.csv`
- `day8_test_confusion_matrix.png`
- `day8_test_predictions.csv`

The model uses only sensor/context features. It excludes all target labels,
scenario labels, episode IDs, and injected-spike metadata.

## 5. Run tests

```bash
python -m pytest -q
```

Four new tests are included. If all previous tests remain, expect 29 passing
tests.

## 6. Git

```bash
git add backend/analytics/day8_robust_dataset.py backend/analytics/day8_train_point_detector.py tests/test_day8_robust_ml.py DAY8_README.md
git commit -m "add episode-level evaluation and point anomaly detector"
git push
```

## Interpretation and limitations

- The 2–8°C defaults are illustrative project settings, not validated
  product-specific limits.
- `point_anomaly_label` combines a temperature excursion and a deliberately
  injected sensor spike. This target detects unusual readings, not root cause.
- `sensor_spike_injected` is metadata for evaluation and must never be used as
  an input feature.
- Episode-level splitting prevents the same generated episode from leaking
  across splits. It does not prove generalisation to real fleets, sites,
  products, or sensor hardware.
- Do not use this model to decide whether a pharmaceutical batch is safe,
  damaged, releasable, or discardable.
