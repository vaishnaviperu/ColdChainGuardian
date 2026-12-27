import pandas as pd
import pytest

from backend.analytics.day9_model_evaluation import find_column, resolve_features

def test_find_column_resolves_first_available_alias():
    df = pd.DataFrame({"temp": [2.0], "temperature": [3.0]})
    assert find_column(df, ["temperature", "temp"], "temperature") == "temperature"

def test_find_column_raises_clear_error():
    with pytest.raises(ValueError, match="Could not find target"):
        find_column(pd.DataFrame({"x": [1]}), ["label"], "target")

def test_resolve_features_accepts_day8_style_columns():
    df = pd.DataFrame({
        "temperature": [3.0],
        "ambient_temperature": [20.0],
        "cooling_on": [1],
        "door_open": [0],
        "temperature_rate": [0.1],
        "rolling_mean": [3.1],
        "rolling_std": [0.2],
    })
    assert len(resolve_features(df)) == 7

def test_resolve_features_excludes_labels_and_ids():
    df = pd.DataFrame({
        "temperature": [3.0],
        "ambient_temperature": [20.0],
        "cooling_on": [1],
        "door_open": [0],
        "temperature_rate": [0.1],
        "rolling_mean": [3.1],
        "rolling_std": [0.2],
        "point_anomaly_label": [1],
        "episode_id": ["E1"],
    })
    features = resolve_features(df)
    assert "point_anomaly_label" not in features
    assert "episode_id" not in features
