# ColdChain Guardian — Day 9

## Goal
Evaluate the Day 8 point-anomaly detector beyond a single accuracy score.
Day 9 adds feature importance, held-out permutation importance, confusion
matrix, false-positive/false-negative inspection, and per-episode/per-scenario
performance breakdowns.

## Prerequisites
- Day 8 dataset generator has been run.
- Dependencies from the project requirements are installed.
- The Day 8 dataset contains train and test split labels at the episode level.

## Run
From the repository root:

```bash
python -m backend.analytics.day9_model_evaluation
```

If your Day 8 CSV is stored elsewhere:

```bash
python -m backend.analytics.day9_model_evaluation --input path/to/day8_episode_split_dataset.csv
```

Optional arguments:

```bash
python -m backend.analytics.day9_model_evaluation --input outputs/day8_episode_split_dataset.csv --output-dir outputs/day9 --seed 42 --trees 300
```

## Outputs
Created in `outputs/day9/`:

| File | Purpose |
|---|---|
| `day9_metrics.json` | Test metrics, split sizes and episode overlap check |
| `day9_classification_report.csv` | Precision, recall and F1 by class |
| `day9_confusion_matrix.csv` | TP/TN/FP/FN counts |
| `day9_feature_importance.csv` | Random Forest impurity-based feature importance |
| `day9_permutation_importance.csv` | Feature importance measured on held-out test data |
| `day9_test_predictions_with_errors.csv` | Test predictions, probabilities and error type |
| `day9_misclassified_readings.csv` | Only false positives and false negatives |
| `day9_episode_metrics.csv` | Metrics for each held-out episode |
| `day9_scenario_metrics.csv` | Metrics grouped by fault scenario, when available |

## Important interpretation
- The script trains a fresh Random Forest using only the Day 8 training episodes.
  Validation and test episodes are not used for fitting.
- Episode IDs are checked for overlap between train and test. An overlap stops
  the run rather than silently allowing leakage.
- Episode IDs, scenario labels, targets, and injected-fault metadata are never
  used as model features.
- Permutation importance is computed on the held-out test set. It is useful
  for diagnosis but should not be interpreted as causal evidence.
- If there are zero errors, the misclassified-readings CSV will contain only
  its header. This is a valid outcome for the synthetic benchmark.
- A high score on simulated data is not evidence of real-world clinical,
  pharmaceutical, or regulatory performance. Validate on independent real
  telemetry before making operational claims.

## Verify
```bash
python -m pytest -q
```

Four Day 9 helper tests are added. The expected total is 33 only if the
previous 29 tests are still present and passing.
