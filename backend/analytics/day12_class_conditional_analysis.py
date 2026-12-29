
from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day12_class_conditional_analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "target"
SHIPMENT = "shipment_id"

FEATURES = [
    "W60_T_mean",
    "W60_T_std",
    "W60_T_min",
    "W60_T_max",
    "W60_T_range",
    "W60_delta",
    "W60_slope",
    "W60_spatial_range_mean",
    "W60_spatial_range_max",
    "W60_spatial_std_mean",
    "W60_hot_ratio_mean",
    "W60_hot_ratio_max",
    "W60_over_auc_mean",
    "W60_over_auc_max",
    "W60_under_auc_mean",
    "W60_under_auc_max",
    "W60_over_dur_mean",
    "W60_under_dur_mean",
]


def standardized_difference(normal, risk):
    normal = normal.dropna()
    risk = risk.dropna()

    if len(normal) < 2 or len(risk) < 2:
        return np.nan

    pooled = np.sqrt(
        (normal.var() + risk.var()) / 2
    )

    if pooled == 0 or pd.isna(pooled):
        return np.nan

    return (risk.mean() - normal.mean()) / pooled


def main():
    df = pd.read_csv(DATA_FILE)

    required = FEATURES + [TARGET, SHIPMENT]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET, SHIPMENT]).copy()
    df[TARGET] = df[TARGET].astype(int)

    records = []

    for shipment in sorted(df[SHIPMENT].unique()):
        subset = df[df[SHIPMENT] == shipment]

        normal = subset[subset[TARGET] == 0]
        risk = subset[subset[TARGET] == 1]

        for feature in FEATURES:
            normal_values = pd.to_numeric(
                normal[feature], errors="coerce"
            )
            risk_values = pd.to_numeric(
                risk[feature], errors="coerce"
            )

            records.append({
                "shipment": shipment,
                "feature": feature,
                "normal_count": normal_values.notna().sum(),
                "risk_count": risk_values.notna().sum(),
                "normal_mean": normal_values.mean(),
                "risk_mean": risk_values.mean(),
                "normal_median": normal_values.median(),
                "risk_median": risk_values.median(),
                "standardized_difference": (
                    standardized_difference(
                        normal_values, risk_values
                    )
                ),
            })

    detailed = pd.DataFrame(records)

    detailed.to_csv(
        OUTPUT_DIR / "day12_class_conditional_by_shipment.csv",
        index=False,
    )

    summary = (
        detailed.groupby("feature")
        .agg(
            mean_absolute_difference=(
                "standardized_difference",
                lambda x: x.abs().mean()
            ),
            positive_shipments=(
                "standardized_difference",
                lambda x: int((x > 0).sum())
            ),
            negative_shipments=(
                "standardized_difference",
                lambda x: int((x < 0).sum())
            ),
            valid_shipments=(
                "standardized_difference",
                "count"
            ),
        )
        .reset_index()
        .sort_values(
            "mean_absolute_difference",
            ascending=False,
        )
    )

    summary.to_csv(
        OUTPUT_DIR / "day12_class_conditional_summary.csv",
        index=False,
    )

    print("\nDAY 12: CLASS-CONDITIONAL FEATURE ANALYSIS")
    print("\nTOP 10 FEATURES BY MEAN ABSOLUTE DIFFERENCE")

    print(
        summary.head(10)
        .round(4)
        .to_string(index=False)
    )

    print("\nSPATIAL AND TEMPERATURE FEATURES BY SHIPMENT")

    selected = [
        "W60_T_mean",
        "W60_T_max",
        "W60_spatial_range_mean",
        "W60_spatial_range_max",
        "W60_hot_ratio_mean",
        "W60_over_auc_mean",
        "W60_under_auc_mean",
    ]

    print(
        detailed[
            detailed["feature"].isin(selected)
        ][
            [
                "shipment",
                "feature",
                "normal_mean",
                "risk_mean",
                "standardized_difference",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

