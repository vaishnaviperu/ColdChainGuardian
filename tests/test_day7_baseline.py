import json

import pandas as pd
import pytest

from backend.analytics.day5_dataset import generate_dataset
from backend.analytics.day6_analysis import assign_grouped_splits
from backend.analytics.day7_train_baseline import train_and_evaluate


def _prepared_dataset(tmp_path):
    raw = generate_dataset(
        tmp_path / "day5.csv", seed=11, samples_per_scenario=240
    )
    prepared = assign_grouped_splits(raw, seed=42)
    path = tmp_path / "prepared.csv"
    prepared.to_csv(path, index=False)
    return path


def test_baseline_training_writes_model_and_reports(tmp_path):
    source = _prepared_dataset(tmp_path)
    output = tmp_path / "day7"
    result = train_and_evaluate(source, output)

    assert result["selected_model"] in {
        "dummy", "logistic_regression", "random_forest"
    }
    assert 0.0 <= result["test_metrics"]["accuracy"] <= 1.0
    assert (output / "day7_baseline_model.joblib").exists()
    assert (output / "day7_metrics.json").exists()
    assert (output / "day7_test_confusion_matrix.csv").exists()
    assert (output / "day7_test_classification_report.csv").exists()
    assert (output / "day7_test_predictions.csv").exists()

    saved = json.loads((output / "day7_metrics.json").read_text())
    assert saved["target"] == "anomaly_label"
    assert "scenario_label" not in saved["features"]


def test_model_does_not_require_scenario_or_target_as_features(tmp_path):
    source = _prepared_dataset(tmp_path)
    result = train_and_evaluate(source, tmp_path / "day7")
    assert "scenario_label" not in result["features"]
    assert "anomaly_label" not in result["features"]
    assert "excursion_label" not in result["features"]


def test_missing_required_columns_are_rejected(tmp_path):
    source = tmp_path / "bad.csv"
    pd.DataFrame({"temperature_c": [4.0], "split": ["train"]}).to_csv(
        source, index=False
    )
    with pytest.raises(ValueError, match="missing columns"):
        train_and_evaluate(source, tmp_path / "day7")
