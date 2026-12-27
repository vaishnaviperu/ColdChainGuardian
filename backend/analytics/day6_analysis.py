"""Day 6: exploratory analysis and leakage-aware ML dataset preparation."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "temperature_c",
    "ambient_temperature_c",
    "cooling_on",
    "door_open",
    "temperature_rate_c_per_min",
    "rolling_mean_3",
    "rolling_std_3",
]
TARGET_COLUMN = "anomaly_label"
REQUIRED_COLUMNS = {
    "episode_id", "time_min", "scenario_label", TARGET_COLUMN,
    "excursion_label", *FEATURE_COLUMNS,
}


def assign_grouped_splits(
    data: pd.DataFrame, *, seed: int = 42
) -> pd.DataFrame:
    """Assign contiguous 30-minute episode windows to 60/20/20 splits.

    A group is an episode plus a 30-minute time block. Rows from a group are
    never distributed across splits. Each scenario is independently shuffled
    at the group level so all scenarios appear in train/validation/test.
    """
    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")

    result = data.copy()
    result["_group_id"] = (
        result["episode_id"].astype(str)
        + "__BLOCK_"
        + (pd.to_numeric(result["time_min"], errors="raise") // 30)
          .astype(int).astype(str)
    )
    result["split"] = ""

    rng = np.random.default_rng(seed)
    group_table = result[["_group_id", "scenario_label"]].drop_duplicates()

    for scenario, rows in group_table.groupby("scenario_label"):
        groups = rows["_group_id"].to_numpy(copy=True)
        rng.shuffle(groups)
        n = len(groups)
        if n < 3:
            raise ValueError(
                f"Scenario '{scenario}' has only {n} groups; at least 3 are needed."
            )
        n_train = max(1, int(round(n * 0.60)))
        n_val = max(1, int(n * 0.20))
        if n_train + n_val >= n:
            n_train = n - 2
            n_val = 1
        train_groups = set(groups[:n_train])
        val_groups = set(groups[n_train:n_train + n_val])
        test_groups = set(groups[n_train + n_val:])

        result.loc[result["_group_id"].isin(train_groups), "split"] = "train"
        result.loc[result["_group_id"].isin(val_groups), "split"] = "validation"
        result.loc[result["_group_id"].isin(test_groups), "split"] = "test"

    # Remove internal grouping helper; retain source episode_id for audit.
    return result.drop(columns=["_group_id"])


def run_day6(input_csv: str | Path, output_dir: str | Path, *, seed: int = 42):
    input_path = Path(input_csv)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    data = pd.read_csv(input_path)
    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(f"Input CSV is missing columns: {sorted(missing)}")

    # Basic data-quality report.
    quality = pd.DataFrame({
        "column": data.columns,
        "dtype": [str(data[c].dtype) for c in data.columns],
        "missing_values": [int(data[c].isna().sum()) for c in data.columns],
        "unique_values": [int(data[c].nunique(dropna=True)) for c in data.columns],
    })
    quality.to_csv(out / "day6_data_quality.csv", index=False)

    # Descriptive statistics and scenario-level summaries.
    data[FEATURE_COLUMNS].describe().T.to_csv(out / "day6_feature_summary.csv")
    scenario_summary = data.groupby("scenario_label").agg(
        rows=("sample_id", "count"),
        mean_temperature_c=("temperature_c", "mean"),
        min_temperature_c=("temperature_c", "min"),
        max_temperature_c=("temperature_c", "max"),
        excursion_rate=("excursion_label", "mean"),
        anomaly_rate=(TARGET_COLUMN, "mean"),
    ).reset_index()
    scenario_summary.to_csv(out / "day6_scenario_summary.csv", index=False)

    # Correlation is descriptive only; labels are not model input features.
    data[FEATURE_COLUMNS + [TARGET_COLUMN, "excursion_label"]].corr(
        numeric_only=True
    ).to_csv(out / "day6_correlation_matrix.csv")

    # A blocked group split: contiguous 30-minute chunks stay together.
    split_data = assign_grouped_splits(data, seed=seed)
    split_data.to_csv(out / "day6_dataset_with_splits.csv", index=False)

    split_summary = split_data.groupby(["split", "scenario_label"]).size().unstack(
        fill_value=0
    )
    split_summary.to_csv(out / "day6_split_summary.csv")

    # Create charts if matplotlib is installed; analysis tables remain available
    # even in minimal environments.
    charts_created = []
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        plt.figure(figsize=(9, 5))
        for scenario, group in data.groupby("scenario_label"):
            plt.plot(group["time_min"], group["temperature_c"], label=scenario, alpha=0.8)
        plt.axhspan(2, 8, alpha=0.12, label="Illustrative 2–8°C band")
        plt.xlabel("Simulated time (minutes)")
        plt.ylabel("Temperature (°C)")
        plt.title("Synthetic temperature traces by scenario")
        plt.legend(fontsize=7, ncol=2)
        plt.tight_layout()
        path = out / "day6_temperature_traces.png"
        plt.savefig(path, dpi=150)
        plt.close()
        charts_created.append(path.name)

        plt.figure(figsize=(8, 5))
        data.boxplot(column="temperature_c", by="scenario_label", rot=25)
        plt.suptitle("")
        plt.title("Temperature distribution by scenario")
        plt.xlabel("Scenario")
        plt.ylabel("Temperature (°C)")
        plt.tight_layout()
        path = out / "day6_temperature_boxplot.png"
        plt.savefig(path, dpi=150)
        plt.close()
        charts_created.append(path.name)
    except ImportError:
        pass

    return {
        "rows": len(data),
        "quality_file": "day6_data_quality.csv",
        "scenario_file": "day6_scenario_summary.csv",
        "split_file": "day6_dataset_with_splits.csv",
        "split_summary": split_summary,
        "charts": charts_created,
    }


def main():
    parser = argparse.ArgumentParser(description="ColdChain Guardian Day 6 analysis")
    parser.add_argument("--input", default="outputs/day5_synthetic_dataset.csv")
    parser.add_argument("--output-dir", default="outputs/day6")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    result = run_day6(args.input, args.output_dir, seed=args.seed)
    print("=== ColdChain Guardian: Day 6 analysis complete ===")
    print(f"Rows analysed: {result['rows']}")
    print(f"Data quality: {result['quality_file']}")
    print(f"Scenario summary: {result['scenario_file']}")
    print(f"Split dataset: {result['split_file']}")
    print("\nSplit distribution:")
    print(result["split_summary"].to_string())
    if result["charts"]:
        print("\nCharts created:")
        for chart in result["charts"]:
            print(f"- {chart}")
    else:
        print("\nCharts skipped (optional dependency missing). Install with: pip install matplotlib")
    print(f"\nAll Day 6 files saved under: {args.output_dir}")


if __name__ == "__main__":
    main()
