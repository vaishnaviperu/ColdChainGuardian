
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    fbeta_score,
    balanced_accuracy_score,
    confusion_matrix,
)

INPUT_FILE = Path(
    "outputs/day15_calibrated_decisions/"
    "day15_nested_oof_predictions.csv"
)

THRESHOLD_FILE = Path(
    "outputs/day15_calibrated_decisions/"
    "day15_selected_thresholds.csv"
)

OUTPUT_DIR = Path("outputs/day16_threshold_sensitivity")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

THRESHOLDS = np.round(
    np.arange(0.05, 0.501, 0.01), 2
)


def evaluate(y, probabilities, threshold):
    predictions = (
        np.asarray(probabilities) >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y, predictions, labels=[0, 1]
    ).ravel()

    return {
        "threshold": threshold,
        "precision": precision_score(
            y, predictions, zero_division=0
        ),
        "recall": recall_score(
            y, predictions, zero_division=0
        ),
        "f2": fbeta_score(
            y, predictions, beta=2, zero_division=0
        ),
        "balanced_accuracy": balanced_accuracy_score(
            y, predictions
        ),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "true_negatives": int(tn),
    }


def main():
    predictions = pd.read_csv(INPUT_FILE)
    selected = pd.read_csv(THRESHOLD_FILE)

    all_results = []

    configurations = {
        "Original": "raw_probability",
        "Platt": "platt_probability",
    }

    for method, probability_column in configurations.items():
        print(f"\nAnalysing {method} probabilities...")

        for threshold in THRESHOLDS:
            metrics = evaluate(
                predictions["actual"],
                predictions[probability_column],
                threshold,
            )

            metrics["method"] = method
            all_results.append(metrics)

    sensitivity = pd.DataFrame(all_results)

    sensitivity.to_csv(
        OUTPUT_DIR / "day16_threshold_sensitivity.csv",
        index=False,
    )

    # Evaluate the selected thresholds from Day 15.
    selected_records = []

    for _, row in selected.iterrows():
        shipment = row["held_out_shipment"]

        subset = predictions[
            predictions["shipment_id"] == shipment
        ]

        for method, probability_column, threshold_column in [
            ("Original", "raw_probability", "raw_threshold"),
            ("Platt", "platt_probability", "platt_threshold"),
        ]:
            threshold = float(row[threshold_column])

            metrics = evaluate(
                subset["actual"],
                subset[probability_column],
                threshold,
            )

            metrics["shipment"] = shipment
            metrics["method"] = method
            selected_records.append(metrics)

    selected_df = pd.DataFrame(selected_records)

    selected_df.to_csv(
        OUTPUT_DIR / "day16_selected_threshold_performance.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("DAY 16: BEST POOLED THRESHOLDS")
    print("=" * 75)

    for method in configurations:
        subset = sensitivity[
            sensitivity["method"] == method
        ]

        best = subset.loc[subset["f2"].idxmax()]

        print(
            f"\n{method}: threshold={best['threshold']:.2f}, "
            f"F2={best['f2']:.4f}, "
            f"recall={best['recall']:.4f}, "
            f"precision={best['precision']:.4f}, "
            f"FP={int(best['false_positives'])}, "
            f"FN={int(best['false_negatives'])}"
        )

    print("\n" + "=" * 75)
    print("DAY 16: SELECTED OUTER-FOLD THRESHOLD PERFORMANCE")
    print("=" * 75)

    print(
        selected_df[
            [
                "shipment",
                "method",
                "threshold",
                "precision",
                "recall",
                "f2",
                "false_positives",
                "false_negatives",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

