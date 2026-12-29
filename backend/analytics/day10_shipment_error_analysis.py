
from pathlib import Path

import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day10_shipment_error_analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "target"
SHIPMENT = "shipment_id"
THRESHOLD = 0.50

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


def create_model():
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(
            class_weight="balanced",
            max_iter=5000,
            random_state=42,
        )),
    ])


def calculate_metrics(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(
        y_true, y_pred, labels=[0, 1]
    ).ravel()

    return {
        "total_rows": len(y_true),
        "normal_rows": int((y_true == 0).sum()),
        "risk_rows": int((y_true == 1).sum()),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "accuracy": accuracy_score(y_true, y_pred),
        "balanced_accuracy": balanced_accuracy_score(
            y_true, y_pred
        ),
        "precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "f1": f1_score(
            y_true, y_pred, zero_division=0
        ),
    }


def main():
    print("Loading early-warning cohort...")
    df = pd.read_csv(DATA_FILE)

    required = FEATURES + [TARGET, SHIPMENT]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df = df.dropna(subset=[TARGET, SHIPMENT]).copy()
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET])
    df[TARGET] = df[TARGET].astype(int)

    if not set(df[TARGET].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only 0 and 1.")

    print(f"Rows: {len(df)}")
    print(f"Shipments: {sorted(df[SHIPMENT].unique())}")
    print(f"Threshold: {THRESHOLD}")

    all_predictions = []
    shipment_metrics = []

    for held_out in sorted(df[SHIPMENT].unique()):
        train = df[df[SHIPMENT] != held_out]
        test = df[df[SHIPMENT] == held_out]

        model = create_model()

        model.fit(train[FEATURES], train[TARGET])

        probabilities = model.predict_proba(
            test[FEATURES]
        )[:, 1]

        predictions = (
            probabilities >= THRESHOLD
        ).astype(int)

        result = test.copy()
        result["predicted_probability"] = probabilities
        result["predicted_label"] = predictions
        result["error_type"] = "Correct"

        result.loc[
            (result[TARGET] == 0) &
            (result["predicted_label"] == 1),
            "error_type"
        ] = "False Positive"

        result.loc[
            (result[TARGET] == 1) &
            (result["predicted_label"] == 0),
            "error_type"
        ] = "False Negative"

        result.loc[
            (result[TARGET] == 1) &
            (result["predicted_label"] == 1),
            "error_type"
        ] = "True Positive"

        result.loc[
            (result[TARGET] == 0) &
            (result["predicted_label"] == 0),
            "error_type"
        ] = "True Negative"

        all_predictions.append(result)

        metrics = calculate_metrics(
            test[TARGET], predictions
        )
        metrics["shipment"] = held_out
        shipment_metrics.append(metrics)

        print(
            f"\n{held_out}: "
            f"Recall={metrics['recall']:.3f}, "
            f"Precision={metrics['precision']:.3f}, "
            f"FP={metrics['false_positives']}, "
            f"FN={metrics['false_negatives']}"
        )

    predictions_df = pd.concat(
        all_predictions, ignore_index=True
    )

    metrics_df = pd.DataFrame(shipment_metrics)

    predictions_df.to_csv(
        OUTPUT_DIR / "day10_oof_predictions_and_errors.csv",
        index=False,
    )

    metrics_df.to_csv(
        OUTPUT_DIR / "day10_shipment_metrics.csv",
        index=False,
    )

    error_summary = (
        predictions_df.groupby(
            ["shipment_id", "error_type"]
        )
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    error_summary.to_csv(
        OUTPUT_DIR / "day10_error_summary.csv",
        index=False,
    )

    print("\n" + "=" * 80)
    print("DAY 10: SHIPMENT-LEVEL METRICS")
    print("=" * 80)

    display_columns = [
        "shipment",
        "total_rows",
        "true_positives",
        "false_positives",
        "false_negatives",
        "precision",
        "recall",
        "f1",
        "balanced_accuracy",
    ]

    print(
        metrics_df[display_columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n" + "=" * 80)
    print("DAY 10: ERROR COUNTS BY SHIPMENT")
    print("=" * 80)
    print(error_summary.to_string(index=False))

    print("\n" + "=" * 80)
    print("POOLED OUT-OF-FOLD METRICS")
    print("=" * 80)

    pooled = calculate_metrics(
        predictions_df[TARGET],
        predictions_df["predicted_label"],
    )

    for metric, value in pooled.items():
        print(f"{metric}: {value}")

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

