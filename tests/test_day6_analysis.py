import pandas as pd
import pytest

from backend.analytics.day5_dataset import generate_dataset
from backend.analytics.day6_analysis import assign_grouped_splits, run_day6


def test_grouped_split_keeps_time_blocks_together_and_all_scenarios_present(tmp_path):
    source = tmp_path / "day5.csv"
    data = generate_dataset(source, samples_per_scenario=240)
    split = assign_grouped_splits(data, seed=42)

    assert set(split["split"]) == {"train", "validation", "test"}
    for _, group in split.groupby(["episode_id", split["time_min"] // 30]):
        assert group["split"].nunique() == 1

    for split_name in ("train", "validation", "test"):
        assert set(split.loc[split["split"] == split_name, "scenario_label"]) == set(
            data["scenario_label"].unique()
        )


def test_day6_writes_analysis_outputs(tmp_path):
    source = tmp_path / "day5.csv"
    output = tmp_path / "day6"
    generate_dataset(source, samples_per_scenario=240)

    result = run_day6(source, output)
    assert result["rows"] == 1440
    assert (output / "day6_data_quality.csv").exists()
    assert (output / "day6_scenario_summary.csv").exists()
    assert (output / "day6_correlation_matrix.csv").exists()
    assert (output / "day6_dataset_with_splits.csv").exists()
    assert (output / "day6_split_summary.csv").exists()


def test_missing_required_column_is_rejected():
    with pytest.raises(ValueError, match="missing required columns"):
        assign_grouped_splits(pd.DataFrame({"temperature_c": [4.0]}))
