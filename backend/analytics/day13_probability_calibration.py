
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
)

INPUT_FILE = Path(
    "outputs/day10_shipment_error_analysis/"
    "day10_oof_predictions_and_errors.csv"
)

OUTPUT_DIR = Path("outputs/day13_probability_calibration")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "target"
SHIPMENT = "shipment_id"
PROBABILITY = "predicted_probability"

N_BINS = 5


def calculate_ece(y, probabilities):
    data = pd.DataFrame({
        "actual": np.asarray(y),
        "probability": np.asarray(probabilities),
    })

    data["bin"] = pd.qcut(
        data["probability"],
        q=N_BINS,
        labels=False,
        duplicates="drop",
    )

    ece = 0.0
    details = []

    for bin_id, group in data.groupby("bin"):
        observed = group["actual"].mean()
        predicted = group["probability"].mean()
        weight = len(group) / len(data)

        ece += weight * abs(observed - predicted)

        details.append({
            "bin": int(bin_id),
            "rows": len(group),
            "mean_predicted_probability": predicted,
            "observed_positive_rate": observed,
            "absolute_gap": abs(observed - predicted),
        })

    return ece, pd.DataFrame(details)


def evaluate_group(group, group_name):
    y = group[TARGET].astype(int)
    p = group[PROBABILITY].astype(float)

    if y.nunique() < 2:
        ap = np.nan
    else:
        ap = average_precision_score(y, p)

    ece, _ = calculate_ece(y, p)

    return {
        "shipment": group_name,
        "rows": len(group),
        "positive_rate": y.mean(),
        "mean_predicted_probability": p.mean(),
        "average_precision": ap,
        "brier_score": brier_score_loss(y, p),
        "log_loss": log_loss(y, p, labels=[0, 1]),
        "ece": ece,
    }


def main():
    print("Loading Day 10 out-of-fold predictions...")

    df = pd.read_csv(INPUT_FILE)

    required = [TARGET, SHIPMENT, PROBABILITY]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df[PROBABILITY] = pd.to_numeric(
        df[PROBABILITY], errors="coerce"
    )

    df = df.dropna(subset=required).copy()

    df[TARGET] = df[TARGET].astype(int)
    df[PROBABILITY] = df[PROBABILITY].clip(1e-7, 1 - 1e-7)

    print(f"Rows: {len(df)}")
    print(f"Shipments: {sorted(df[SHIPMENT].unique())}")

    results = []

    for shipment in sorted(df[SHIPMENT].unique()):
        group = df[df[SHIPMENT] == shipment]
        results.append(evaluate_group(group, shipment))

    results.append(evaluate_group(df, "POOLED"))

    metrics = pd.DataFrame(results)

    metrics.to_csv(
        OUTPUT_DIR / "day13_calibration_metrics.csv",
        index=False,
    )

    overall_ece, overall_bins = calculate_ece(
        df[TARGET], df[PROBABILITY]
    )

    overall_bins.to_csv(
        OUTPUT_DIR / "day13_pooled_reliability_bins.csv",
        index=False,
    )

    shipment_bins = []

    for shipment in sorted(df[SHIPMENT].unique()):
        group = df[df[SHIPMENT] == shipment]
        _, bins = calculate_ece(
            group[TARGET], group[PROBABILITY]
        )

        bins["shipment"] = shipment
        shipment_bins.append(bins)

    pd.concat(
        shipment_bins,
        ignore_index=True,
    ).to_csv(
        OUTPUT_DIR / "day13_shipment_reliability_bins.csv",
        index=False,
    )

    print("\nDAY 13: CALIBRATION METRICS")
    print(
        metrics.round(4).to_string(index=False)
    )

    print("\nPOOLED RELIABILITY BINS")
    print(overall_bins.round(4).to_string(index=False))

    print(f"\nPooled ECE: {overall_ece:.4f}")
    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

