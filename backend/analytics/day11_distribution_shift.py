
from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day11_distribution_shift")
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

EPSILON = 1e-6
N_BINS = 10


def calculate_psi(reference, comparison):
    reference = np.asarray(reference, dtype=float)
    comparison = np.asarray(comparison, dtype=float)

    edges = np.unique(
        np.quantile(
            reference,
            np.linspace(0, 1, N_BINS + 1)
        )
    )

    if len(edges) < 2:
        return 0.0

    edges[0] = -np.inf
    edges[-1] = np.inf

    ref_counts, _ = np.histogram(reference, bins=edges)
    cmp_counts, _ = np.histogram(comparison, bins=edges)

    ref_pct = ref_counts / max(ref_counts.sum(), 1)
    cmp_pct = cmp_counts / max(cmp_counts.sum(), 1)

    ref_pct = np.clip(ref_pct, EPSILON, None)
    cmp_pct = np.clip(cmp_pct, EPSILON, None)

    return float(
        np.sum(
            (cmp_pct - ref_pct) *
            np.log(cmp_pct / ref_pct)
        )
    )


def main():
    df = pd.read_csv(DATA_FILE)

    required = FEATURES + [TARGET, SHIPMENT]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df = df.dropna(subset=[TARGET, SHIPMENT]).copy()
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET])
    df[TARGET] = df[TARGET].astype(int)

    shipments = sorted(df[SHIPMENT].unique())

    print("DAY 11: SHIPMENT DISTRIBUTION SHIFT ANALYSIS")
    print(f"Rows: {len(df)}")
    print(f"Shipments: {shipments}")

    shift_records = []
    prevalence_records = []

    for held_out in shipments:
        reference = df[df[SHIPMENT] != held_out]
        comparison = df[df[SHIPMENT] == held_out]

        prevalence_records.append({
            "held_out_shipment": held_out,
            "shipment_rows": len(comparison),
            "shipment_positive_rows": int(
                comparison[TARGET].sum()
            ),
            "shipment_positive_rate": comparison[TARGET].mean(),
            "reference_positive_rate": reference[TARGET].mean(),
        })

        for feature in FEATURES:
            ref = pd.to_numeric(
                reference[feature], errors="coerce"
            )
            cmp = pd.to_numeric(
                comparison[feature], errors="coerce"
            )

            ref_missing = ref.isna().mean()
            cmp_missing = cmp.isna().mean()

            ref_valid = ref.dropna()
            cmp_valid = cmp.dropna()

            if len(ref_valid) < 2 or len(cmp_valid) < 2:
                psi = np.nan
                smd = np.nan
            else:
                psi = calculate_psi(ref_valid, cmp_valid)

                scale = ref_valid.std()
                if pd.isna(scale) or scale == 0:
                    smd = np.nan
                else:
                    smd = (
                        cmp_valid.mean() - ref_valid.mean()
                    ) / scale

            shift_records.append({
                "held_out_shipment": held_out,
                "feature": feature,
                "psi": psi,
                "standardized_mean_difference": smd,
                "reference_missing_rate": ref_missing,
                "shipment_missing_rate": cmp_missing,
                "missing_rate_difference": (
                    cmp_missing - ref_missing
                ),
            })

    shifts = pd.DataFrame(shift_records)
    prevalence = pd.DataFrame(prevalence_records)

    shifts.to_csv(
        OUTPUT_DIR / "day11_feature_shift_by_shipment.csv",
        index=False,
    )

    prevalence.to_csv(
        OUTPUT_DIR / "day11_target_prevalence_by_shipment.csv",
        index=False,
    )

    summary = (
        shifts.groupby("feature")
        .agg(
            mean_psi=("psi", "mean"),
            max_psi=("psi", "max"),
            mean_absolute_smd=(
                "standardized_mean_difference",
                lambda x: x.abs().mean()
            ),
            mean_missing_rate_difference=(
                "missing_rate_difference",
                "mean"
            ),
        )
        .reset_index()
        .sort_values("mean_psi", ascending=False)
    )

    summary.to_csv(
        OUTPUT_DIR / "day11_feature_shift_summary.csv",
        index=False,
    )

    print("\nTARGET PREVALENCE BY SHIPMENT")
    print(prevalence.round(4).to_string(index=False))

    print("\nTOP 10 FEATURES BY MEAN PSI")
    print(summary.head(10).round(4).to_string(index=False))

    print("\nPSI interpretation guide:")
    print("Below 0.10: relatively small shift")
    print("0.10 to 0.25: moderate shift")
    print("Above 0.25: substantial shift")

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

