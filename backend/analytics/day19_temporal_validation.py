
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    fbeta_score,
    average_precision_score,
    confusion_matrix,
)


DATA_FILE = Path(
    "data/processed/day2_early_warning_cohort.csv"
)

OUTPUT = Path("outputs/day19_temporal_validation")
OUTPUT.mkdir(parents=True, exist_ok=True)

TRAIN_FRACTION = 0.70
PURGE_MINUTES = 120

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


def make_model(model_type):

    if model_type == "Logistic Regression":
        estimator = LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=42,
        )
    else:
        estimator = DummyClassifier(
            strategy="most_frequent"
        )

    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", estimator),
    ])


def create_temporal_split(df):

    train_parts = []
    test_parts = []
    split_details = []

    for shipment, group in df.groupby("shipment_id"):

        group = group.sort_values(
            "Time"
        ).reset_index(drop=True)

        split_index = int(
            len(group) * TRAIN_FRACTION
        )

        test_start = group.loc[
            split_index, "Time"
        ]

        purge_start = (
            test_start
            - pd.Timedelta(minutes=PURGE_MINUTES)
        )

        train = group[
            group["Time"] < purge_start
        ].copy()

        test = group.iloc[split_index:].copy()

        if train.empty or test.empty:
            raise ValueError(
                f"Empty train/test partition for {shipment}"
            )

        train_parts.append(train)
        test_parts.append(test)

        split_details.append({
            "shipment_id": shipment,
            "total_rows": len(group),
            "train_rows_after_purge": len(train),
            "test_rows": len(test),
            "train_positive_count": int(
                train["target"].sum()
            ),
            "test_positive_count": int(
                test["target"].sum()
            ),
            "train_positive_rate": train["target"].mean(),
            "test_positive_rate": test["target"].mean(),
            "purge_start": purge_start,
            "test_start": test_start,
            "train_start": train["Time"].min(),
            "train_end": train["Time"].max(),
            "test_end": test["Time"].max(),
        })

    train_df = pd.concat(
        train_parts, ignore_index=True
    )

    test_df = pd.concat(
        test_parts, ignore_index=True
    )

    if train_df["target"].nunique() < 2:
        raise ValueError(
            "Pooled training data has only one target class."
        )

    return (
        train_df,
        test_df,
        pd.DataFrame(split_details),
    )


def calculate_metrics(
    y_true,
    probabilities,
    predictions,
):

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    return {
        "rows": len(y_true),
        "positive_rate": np.mean(y_true),
        "accuracy": accuracy_score(
            y_true, predictions
        ),
        "balanced_accuracy": balanced_accuracy_score(
            y_true, predictions
        ),
        "precision": precision_score(
            y_true, predictions,
            zero_division=0
        ),
        "recall": recall_score(
            y_true, predictions,
            zero_division=0
        ),
        "f1": f1_score(
            y_true, predictions,
            zero_division=0
        ),
        "f2": fbeta_score(
            y_true, predictions,
            beta=2,
            zero_division=0
        ),
        "average_precision": average_precision_score(
            y_true, probabilities
        ),
        "true_positives": tp,
        "false_positives": fp,
        "true_negatives": tn,
        "false_negatives": fn,
    }


def main():

    df = pd.read_csv(DATA_FILE)

    df["Time"] = pd.to_datetime(
        df["Time"], errors="raise"
    )

    df = df.sort_values(
        ["shipment_id", "Time"]
    ).reset_index(drop=True)

    required = (
        FEATURES
        + ["shipment_id", "Time", "target"]
    )

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    if df["target"].isna().any():
        raise ValueError(
            "Missing target values detected."
        )

    if not df["target"].isin([0, 1]).all():
        raise ValueError(
            "Target must contain only 0 and 1."
        )

    train_df, test_df, split_details = (
        create_temporal_split(df)
    )

    print("\n" + "=" * 75)
    print("DAY 19: CHRONOLOGICAL SPLIT DETAILS")
    print("=" * 75)

    print(split_details.to_string(index=False))

    print("\nTraining rows:", len(train_df))
    print("Testing rows:", len(test_df))
    print(
        "Training positive rate:",
        round(train_df["target"].mean(), 4)
    )
    print(
        "Testing positive rate:",
        round(test_df["target"].mean(), 4)
    )

    X_train = train_df[FEATURES]
    y_train = train_df["target"].astype(int)

    X_test = test_df[FEATURES]
    y_test = test_df["target"].astype(int)

    prediction_results = []
    metric_results = []

    for model_type in [
        "Dummy",
        "Logistic Regression",
    ]:

        print("\n" + "=" * 75)
        print("MODEL:", model_type)
        print("=" * 75)

        model = make_model(model_type)

        model.fit(X_train, y_train)

        probabilities = model.predict_proba(
            X_test
        )[:, 1]

        predictions = (
            probabilities >= 0.50
        ).astype(int)

        metrics = calculate_metrics(
            y_test,
            probabilities,
            predictions,
        )

        metrics["model"] = model_type
        metric_results.append(metrics)

        print(
            pd.Series({
                key: round(value, 4)
                if isinstance(value, (int, float, np.integer, np.floating))
                else value
                for key, value in metrics.items()
            }).to_string()
        )

        output = test_df[
            ["shipment_id", "Time", "target"]
        ].copy()

        output["probability"] = probabilities
        output["prediction"] = predictions
        output["model"] = model_type

        prediction_results.append(output)

    logistic_predictions = prediction_results[1]

    shipment_metrics = []

    for shipment, group in logistic_predictions.groupby(
        "shipment_id"
    ):

        if group["target"].nunique() < 2:
            print(
                f"Skipping per-shipment metrics for "
                f"{shipment}: only one target class."
            )
            continue

        metrics = calculate_metrics(
            group["target"].astype(int),
            group["probability"],
            group["prediction"],
        )

        metrics["shipment_id"] = shipment
        shipment_metrics.append(metrics)

    summary_df = pd.DataFrame(metric_results)

    predictions_df = pd.concat(
        prediction_results,
        ignore_index=True,
    )

    shipment_df = pd.DataFrame(
        shipment_metrics
    )

    split_details.to_csv(
        OUTPUT / "day19_temporal_split_details.csv",
        index=False,
    )

    summary_df.to_csv(
        OUTPUT / "day19_temporal_model_metrics.csv",
        index=False,
    )

    predictions_df.to_csv(
        OUTPUT / "day19_temporal_predictions.csv",
        index=False,
    )

    shipment_df.to_csv(
        OUTPUT / "day19_shipment_metrics.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("DAY 19: FINAL MODEL COMPARISON")
    print("=" * 75)

    print(
        summary_df.round(4).to_string(
            index=False
        )
    )

    print("\n" + "=" * 75)
    print("DAY 19: LOGISTIC REGRESSION BY SHIPMENT")
    print("=" * 75)

    print(
        shipment_df.round(4).to_string(
            index=False
        )
    )

    print("\nResults saved to:", OUTPUT)


if __name__ == "__main__":
    main()
