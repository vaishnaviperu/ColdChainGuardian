
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day14_calibration_comparison")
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

EPSILON = 1e-7
ECE_BINS = 5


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


def fit_inner_oof_probabilities(train_df, shipments):
    """
    Produce leakage-safe inner out-of-fold probabilities
    using only the outer training shipments.
    """
    records = []

    for inner_shipment in shipments:
        inner_train = train_df[
            train_df[SHIPMENT] != inner_shipment
        ]
        inner_valid = train_df[
            train_df[SHIPMENT] == inner_shipment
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

        for index, probability in zip(
            inner_valid.index, probabilities
        ):
            records.append({
                "index": index,
                "probability": probability,
                "actual": int(inner_valid.loc[index, TARGET]),
            })

    result = pd.DataFrame(records)

    if result.empty or result["actual"].nunique() < 2:
        raise ValueError(
            "Insufficient inner OOF data for calibration."
        )

    return result


def fit_calibrators(inner_oof):
    probabilities = inner_oof["probability"].to_numpy()
    actual = inner_oof["actual"].to_numpy()

    # Platt scaling: logistic regression on the log-odds.
    platt = LogisticRegression(
        max_iter=2000,
        random_state=42,
    )
    platt.fit(safe_logit(probabilities), actual)

    # Isotonic regression: flexible monotonic mapping.
    isotonic = IsotonicRegression(
        y_min=0,
        y_max=1,
        out_of_bounds="clip",
    )
    isotonic.fit(probabilities, actual)

    return platt, isotonic


def expected_calibration_error(y, probabilities):
    data = pd.DataFrame({
        "actual": np.asarray(y),
        "probability": np.asarray(probabilities),
    })

    data["bin"] = pd.qcut(
        data["probability"],
        q=ECE_BINS,
        labels=False,
        duplicates="drop",
    )

    ece = 0.0

    for _, group in data.groupby("bin"):
        gap = abs(
            group["actual"].mean()
            - group["probability"].mean()
        )
        ece += len(group) / len(data) * gap

    return float(ece)


def calculate_metrics(y, probabilities):
    y = np.asarray(y).astype(int)
    p = np.clip(
        np.asarray(probabilities),
        EPSILON,
        1 - EPSILON,
    )

    return {
        "rows": len(y),
        "positive_rate": y.mean(),
        "mean_predicted_probability": p.mean(),
        "average_precision": average_precision_score(y, p),
        "brier_score": brier_score_loss(y, p),
        "log_loss": log_loss(y, p, labels=[0, 1]),
        "ece": expected_calibration_error(y, p),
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
    print("Calibration: nested shipment-aware OOF")

    all_predictions = []

    for outer_shipment in shipments:
        print(f"\nOuter held-out shipment: {outer_shipment}")

        outer_train = df[
            df[SHIPMENT] != outer_shipment
        ]
        outer_test = df[
            df[SHIPMENT] == outer_shipment
        ]

        # Step 1: Generate inner OOF predictions using
        # only the five outer training shipments.
        inner_oof = fit_inner_oof_probabilities(
            outer_train,
            sorted(outer_train[SHIPMENT].unique()),
        )

        # Step 2: Fit calibration mappings on inner OOF data.
        platt, isotonic = fit_calibrators(inner_oof)

        # Step 3: Train the final base model on all
        # five outer training shipments.
        model = create_model()
        model.fit(
            outer_train[FEATURES],
            outer_train[TARGET],
        )

        # Step 4: Predict the untouched outer shipment.
        raw = model.predict_proba(
            outer_test[FEATURES]
        )[:, 1]

        platt_prob = platt.predict_proba(
            safe_logit(raw)
        )[:, 1]

        isotonic_prob = isotonic.predict(raw)

        for index, (_, row) in enumerate(outer_test.iterrows()):
            all_predictions.append({
                "shipment_id": outer_shipment,
                "row_index": row.name,
                "actual": int(row[TARGET]),
                "raw_probability": raw[index],
                "platt_probability": platt_prob[index],
                "isotonic_probability": isotonic_prob[index],
            })

        print(
            f"Test rows: {len(outer_test)} | "
            f"Inner calibration rows: {len(inner_oof)}"
        )

    predictions = pd.DataFrame(all_predictions)

    predictions.to_csv(
        OUTPUT_DIR / "day14_nested_oof_probabilities.csv",
        index=False,
    )

    methods = {
        "Original": "raw_probability",
        "Platt Scaling": "platt_probability",
        "Isotonic": "isotonic_probability",
    }

    records = []

    for method, column in methods.items():
        pooled = calculate_metrics(
            predictions["actual"],
            predictions[column],
        )
        pooled["method"] = method
        pooled["shipment"] = "POOLED"
        records.append(pooled)

        for shipment in shipments:
            subset = predictions[
                predictions["shipment_id"] == shipment
            ]

            metrics = calculate_metrics(
                subset["actual"],
                subset[column],
            )
            metrics["method"] = method
            metrics["shipment"] = shipment
            records.append(metrics)

    results = pd.DataFrame(records)

    results.to_csv(
        OUTPUT_DIR / "day14_calibration_metrics.csv",
        index=False,
    )

    print("\n" + "=" * 85)
    print("DAY 14: POOLED CALIBRATION COMPARISON")
    print("=" * 85)

    print(
        results[results["shipment"] == "POOLED"][
            [
                "method",
                "positive_rate",
                "mean_predicted_probability",
                "average_precision",
                "brier_score",
                "log_loss",
                "ece",
            ]
        ].round(4).to_string(index=False)
    )

    print("\n" + "=" * 85)
    print("DAY 14: SHIPMENT-LEVEL BRIER SCORE AND ECE")
    print("=" * 85)

    print(
        results[results["shipment"] != "POOLED"][
            [
                "shipment",
                "method",
                "brier_score",
                "log_loss",
                "ece",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

