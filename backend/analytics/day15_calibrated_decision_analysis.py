
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day15_calibrated_decisions")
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

THRESHOLDS = np.arange(0.05, 0.951, 0.01)
FIXED_THRESHOLD = 0.50
EPSILON = 1e-7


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


def safe_logit(probabilities):
    p = np.clip(probabilities, EPSILON, 1 - EPSILON)
    return np.log(p / (1 - p)).reshape(-1, 1)


def fit_inner_oof(train_df, shipments):
    records = []

    for held_out in shipments:
        inner_train = train_df[
            train_df[SHIPMENT] != held_out
        ]
        inner_valid = train_df[
            train_df[SHIPMENT] == held_out
        ]

        if inner_train[TARGET].nunique() < 2:
            continue

        model = create_model()
        model.fit(
            inner_train[FEATURES],
            inner_train[TARGET],
        )

        probabilities = model.predict_proba(
            inner_valid[FEATURES]
        )[:, 1]

        for idx, probability in zip(
            inner_valid.index, probabilities
        ):
            records.append({
                "row_index": idx,
                "actual": int(inner_valid.loc[idx, TARGET]),
                "raw_probability": probability,
                "shipment": held_out,
            })

    result = pd.DataFrame(records)

    if result.empty or result["actual"].nunique() < 2:
        raise ValueError("Insufficient inner OOF predictions.")

    return result


def fit_platt(inner_oof):
    calibrator = LogisticRegression(
        max_iter=2000,
        random_state=42,
    )

    calibrator.fit(
        safe_logit(inner_oof["raw_probability"].to_numpy()),
        inner_oof["actual"].to_numpy(),
    )

    return calibrator


def choose_threshold(y_true, probabilities):
    best_threshold = FIXED_THRESHOLD
    best_score = -1

    for threshold in THRESHOLDS:
        predictions = (
            np.asarray(probabilities) >= threshold
        ).astype(int)

        score = fbeta_score(
            y_true,
            predictions,
            beta=2,
            zero_division=0,
        )

        if score > best_score:
            best_score = score
            best_threshold = threshold

    return float(best_threshold), float(best_score)


def calculate_metrics(y_true, probabilities, threshold):
    y_true = np.asarray(y_true).astype(int)
    probabilities = np.asarray(probabilities)

    predictions = (
        probabilities >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    return {
        "rows": len(y_true),
        "positive_rows": int(y_true.sum()),
        "threshold": threshold,
        "accuracy": accuracy_score(y_true, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_true, predictions
        ),
        "precision": precision_score(
            y_true, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_true, predictions, zero_division=0
        ),
        "f1": f1_score(
            y_true, predictions, zero_division=0
        ),
        "f2": fbeta_score(
            y_true, predictions, beta=2, zero_division=0
        ),
        "average_precision": average_precision_score(
            y_true, probabilities
        ),
        "true_positives": int(tp),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
    }


def main():
    print("Loading early-warning cohort...")
    df = pd.read_csv(DATA_FILE)

    required = FEATURES + [TARGET, SHIPMENT]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET, SHIPMENT]).copy()
    df[TARGET] = df[TARGET].astype(int)

    if not set(df[TARGET].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only 0 and 1.")

    shipments = sorted(df[SHIPMENT].unique())

    print(f"Rows: {len(df)}")
    print(f"Shipments: {shipments}")
    print("Threshold objective: inner OOF F2-score")

    prediction_records = []
    threshold_records = []

    for outer_shipment in shipments:
        print(f"\nOuter held-out shipment: {outer_shipment}")

        outer_train = df[
            df[SHIPMENT] != outer_shipment
        ]
        outer_test = df[
            df[SHIPMENT] == outer_shipment
        ]

        # Inner OOF predictions from outer training data only.
        inner_oof = fit_inner_oof(
            outer_train,
            sorted(outer_train[SHIPMENT].unique()),
        )

        # Fit calibration mapping using inner OOF predictions.
        platt = fit_platt(inner_oof)

        inner_raw = inner_oof["raw_probability"].to_numpy()
        inner_actual = inner_oof["actual"].to_numpy()

        inner_platt = platt.predict_proba(
            safe_logit(inner_raw)
        )[:, 1]

        # Select thresholds using inner OOF data.
        raw_threshold, raw_inner_f2 = choose_threshold(
            inner_actual, inner_raw
        )

        platt_threshold, platt_inner_f2 = choose_threshold(
            inner_actual, inner_platt
        )

        # Fit final base model using outer training data.
        model = create_model()
        model.fit(
            outer_train[FEATURES],
            outer_train[TARGET],
        )

        # Predict untouched outer shipment.
        raw_test = model.predict_proba(
            outer_test[FEATURES]
        )[:, 1]

        platt_test = platt.predict_proba(
            safe_logit(raw_test)
        )[:, 1]

        threshold_records.append({
            "held_out_shipment": outer_shipment,
            "raw_threshold": raw_threshold,
            "raw_inner_f2": raw_inner_f2,
            "platt_threshold": platt_threshold,
            "platt_inner_f2": platt_inner_f2,
            "inner_oof_rows": len(inner_oof),
        })

        for idx, (_, row) in enumerate(
            outer_test.iterrows()
        ):
            prediction_records.append({
                "shipment_id": outer_shipment,
                "row_index": row.name,
                "actual": int(row[TARGET]),
                "raw_probability": raw_test[idx],
                "platt_probability": platt_test[idx],
            })

        print(
            f"Raw threshold={raw_threshold:.2f} | "
            f"Platt threshold={platt_threshold:.2f}"
        )

    predictions = pd.DataFrame(prediction_records)
    thresholds = pd.DataFrame(threshold_records)

    predictions.to_csv(
        OUTPUT_DIR / "day15_nested_oof_predictions.csv",
        index=False,
    )

    thresholds.to_csv(
        OUTPUT_DIR / "day15_selected_thresholds.csv",
        index=False,
    )

    strategies = {
        "Original Fixed 0.50": (
            "raw_probability",
            FIXED_THRESHOLD,
        ),
        "Original Tuned": (
            "raw_probability",
            None,
        ),
        "Platt Fixed 0.50": (
            "platt_probability",
            FIXED_THRESHOLD,
        ),
        "Platt Tuned": (
            "platt_probability",
            None,
        ),
    }

    records = []

    for strategy, (column, fixed_threshold) in strategies.items():
        for shipment in shipments:
            subset = predictions[
                predictions["shipment_id"] == shipment
            ]

            if fixed_threshold is not None:
                threshold = fixed_threshold
            elif strategy == "Original Tuned":
                threshold = thresholds.loc[
                    thresholds["held_out_shipment"] == shipment,
                    "raw_threshold",
                ].iloc[0]
            else:
                threshold = thresholds.loc[
                    thresholds["held_out_shipment"] == shipment,
                    "platt_threshold",
                ].iloc[0]

            metrics = calculate_metrics(
                subset["actual"],
                subset[column],
                threshold,
            )

            metrics["strategy"] = strategy
            metrics["shipment"] = shipment
            records.append(metrics)

        # Pooled metrics use each shipment's own
        # inner-selected threshold for tuned strategies.
        if fixed_threshold is not None:
            pooled_thresholds = np.full(
                len(predictions), fixed_threshold
            )
        elif strategy == "Original Tuned":
            threshold_map = thresholds.set_index(
                "held_out_shipment"
            )["raw_threshold"].to_dict()

            pooled_thresholds = predictions[
                "shipment_id"
            ].map(threshold_map).to_numpy()
        else:
            threshold_map = thresholds.set_index(
                "held_out_shipment"
            )["platt_threshold"].to_dict()

            pooled_thresholds = predictions[
                "shipment_id"
            ].map(threshold_map).to_numpy()

        pooled_predictions = (
            predictions[column].to_numpy()
            >= pooled_thresholds
        ).astype(int)

        y = predictions["actual"].to_numpy()

        tn, fp, fn, tp = confusion_matrix(
            y, pooled_predictions, labels=[0, 1]
        ).ravel()

        pooled = {
            "rows": len(y),
            "positive_rows": int(y.sum()),
            "threshold": (
                fixed_threshold
                if fixed_threshold is not None
                else "shipment-specific"
            ),
            "accuracy": accuracy_score(y, pooled_predictions),
            "balanced_accuracy": balanced_accuracy_score(
                y, pooled_predictions
            ),
            "precision": precision_score(
                y, pooled_predictions, zero_division=0
            ),
            "recall": recall_score(
                y, pooled_predictions, zero_division=0
            ),
            "f1": f1_score(
                y, pooled_predictions, zero_division=0
            ),
            "f2": fbeta_score(
                y, pooled_predictions, beta=2,
                zero_division=0
            ),
            "average_precision": average_precision_score(
                y, predictions[column]
            ),
            "true_positives": int(tp),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "strategy": strategy,
            "shipment": "POOLED",
        }

        records.append(pooled)

    results = pd.DataFrame(records)

    results.to_csv(
        OUTPUT_DIR / "day15_decision_metrics.csv",
        index=False,
    )

    print("\n" + "=" * 90)
    print("DAY 15: POOLED DECISION COMPARISON")
    print("=" * 90)

    print(
        results[results["shipment"] == "POOLED"][
            [
                "strategy",
                "accuracy",
                "balanced_accuracy",
                "precision",
                "recall",
                "f1",
                "f2",
                "false_positives",
                "false_negatives",
                "average_precision",
            ]
        ].round(4).to_string(index=False)
    )

    print("\n" + "=" * 90)
    print("DAY 15: SELECTED THRESHOLDS")
    print("=" * 90)
    print(thresholds.round(4).to_string(index=False))

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

