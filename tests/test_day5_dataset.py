import pandas as pd
import pytest

from backend.analytics.day5_dataset import (
    SCENARIOS,
    build_dataset_from_logs,
    generate_dataset,
)


def test_dataset_contains_all_scenarios_and_expected_labels(tmp_path):
    output = tmp_path / "synthetic.csv"
    data = generate_dataset(output, seed=7, samples_per_scenario=60)

    assert output.exists()
    assert set(data["scenario_label"].unique()) == set(SCENARIOS)
    assert len(data) == len(SCENARIOS) * 60
    assert set(data["anomaly_label"].unique()) == {0, 1}
    assert data.loc[data["scenario_label"] == "normal", "anomaly_label"].eq(0).all()
    assert data.loc[data["scenario_label"] != "normal", "anomaly_label"].eq(1).all()


def test_generation_is_reproducible(tmp_path):
    a = generate_dataset(tmp_path / "a.csv", seed=123, samples_per_scenario=50)
    b = generate_dataset(tmp_path / "b.csv", seed=123, samples_per_scenario=50)
    pd.testing.assert_frame_equal(a, b)


def test_invalid_sample_count_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        generate_dataset(tmp_path / "bad.csv", samples_per_scenario=10)


def test_existing_sensor_log_threshold_labelling(tmp_path):
    source = tmp_path / "sensor.csv"
    target = tmp_path / "labelled.csv"
    pd.DataFrame({
        "truck_id": ["TR-01", "TR-01", "TR-02"],
        "time_min": [0, 5, 10],
        "temperature_c": [4.0, 9.2, 7.0],
        "cooling_on": [1, 0, 1],
        "door_open": [0, 0, 1],
    }).to_csv(source, index=False)

    result = build_dataset_from_logs(source, target)
    assert result["excursion_label"].tolist() == [0, 1, 0]
    assert target.exists()
