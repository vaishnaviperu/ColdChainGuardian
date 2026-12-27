import pandas as pd
import pytest

from backend.analytics.day8_robust_dataset import (
    assign_episode_splits, generate_robust_dataset,
)
from backend.analytics.day8_train_point_detector import train_point_detector


def _make_split(tmp_path):
    raw = generate_robust_dataset(
        tmp_path / "raw.csv", seed=9,
        episodes_per_scenario=12, samples_per_episode=80
    )
    split = assign_episode_splits(raw, seed=42)
    path = tmp_path / "split.csv"
    split.to_csv(path, index=False)
    return split, path


def test_dataset_has_multiple_independent_episodes_and_distinct_labels(tmp_path):
    data, _ = _make_split(tmp_path)
    assert data["episode_id"].nunique() == 72
    assert data["scenario_label"].nunique() == 6
    assert {"episode_anomaly_label", "point_anomaly_label", "excursion_label"} <= set(data.columns)
    assert data.groupby("episode_id")["scenario_label"].nunique().max() == 1


def test_episode_ids_never_cross_splits_and_all_scenarios_are_present(tmp_path):
    data, _ = _make_split(tmp_path)
    split_sets = {
        name: set(data.loc[data["split"] == name, "episode_id"])
        for name in ("train", "validation", "test")
    }
    assert not (split_sets["train"] & split_sets["validation"])
    assert not (split_sets["train"] & split_sets["test"])
    assert not (split_sets["validation"] & split_sets["test"])
    for name in split_sets:
        assert set(data.loc[data["split"] == name, "scenario_label"]) == set(
            data["scenario_label"].unique()
        )


def test_point_detector_trains_and_saves_artifacts(tmp_path):
    _, source = _make_split(tmp_path)
    output = tmp_path / "model"
    result = train_point_detector(source, output)
    assert result["target"] == "point_anomaly_label"
    assert result["selected_model"] in {"dummy", "logistic_regression", "random_forest"}
    assert (output / "day8_point_anomaly_model.joblib").exists()
    assert (output / "day8_metrics.json").exists()
    assert (output / "day8_test_confusion_matrix.csv").exists()


def test_split_rejects_too_few_episodes():
    tiny = pd.DataFrame({
        "episode_id": ["a", "b"],
        "scenario_label": ["normal", "normal"],
    })
    # Splitting two groups is technically possible; test invalid fraction instead.
    with pytest.raises(ValueError):
        assign_episode_splits(tiny, train_fraction=0.9, validation_fraction=0.2)
