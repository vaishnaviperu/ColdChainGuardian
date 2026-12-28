
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    fbeta_score,
    average_precision_score,
)

DATA = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT = Path("outputs/day3_threshold")

OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA)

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

X = df[FEATURES]
y = df["target"].astype(int)
groups = df["shipment_id"]

def make_model():
    return Pipeline([
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(
            class_weight="balanced",
            max_iter=3000,
            random_state=42
        ))
    ])

def choose_threshold(y_true, probabilities):
    thresholds = np.arange(0.05, 0.96, 0.01)

    scores = []

    for threshold in thresholds:
        predictions = (
            probabilities >= threshold
        ).astype(int)

        scores.append(
            fbeta_score(
                y_true,
                predictions,
                beta=2,
                zero_division=0
            )
        )

    best_index = int(np.argmax(scores))

    return float(thresholds[best_index]), float(scores[best_index])

shipments = sorted(groups.unique())

oof_predictions = np.zeros(len(df), dtype=int)
oof_probabilities = np.zeros(len(df), dtype=float)

fold_metrics = []

for outer_test_shipment in shipments:

    print("\n" + "=" * 55)
    print("OUTER TEST SHIPMENT:", outer_test_shipment)

    outer_test = groups == outer_test_shipment
    outer_train = ~outer_test

    X_train = X.loc[outer_train]
    y_train = y.loc[outer_train]
    groups_train = groups.loc[outer_train]

    X_test = X.loc[outer_test]
    y_test = y.loc[outer_test]

    # Inner leave-one-shipment-out predictions
    inner_probabilities = np.zeros(len(X_train))
    inner_positions = np.zeros(len(X_train), dtype=bool)

    for inner_shipment in sorted(groups_train.unique()):

        inner_test = (
            groups_train == inner_shipment
        ).to_numpy()

        inner_train = ~inner_test

        model = make_model()

        model.fit(
            X_train.iloc[inner_train],
            y_train.iloc[inner_train]
        )

        inner_probabilities[inner_test] = (
            model.predict_proba(
                X_train.iloc[inner_test]
            )[:, 1]
        )

        inner_positions[inner_test] = True

    if not inner_positions.all():
        raise RuntimeError("Incomplete inner predictions")

    # Select threshold using training shipments only
    threshold, inner_f2 = choose_threshold(
        y_train.to_numpy(),
        inner_probabilities
    )

    # Fit on all outer training shipments
    final_model = make_model()

    final_model.fit(X_train, y_train)

    probabilities = final_model.predict_proba(X_test)[:, 1]

    predictions = (
        probabilities >= threshold
    ).astype(int)

    oof_probabilities[outer_test.to_numpy()] = probabilities
    oof_predictions[outer_test.to_numpy()] = predictions

    fold_metrics.append({
        "shipment": outer_test_shipment,
        "threshold": threshold,
        "inner_training_f2": inner_f2,
        "positive_support": int(y_test.sum()),
        "precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "f1": f1_score(
            y_test, predictions, zero_division=0
        ),
        "f2": fbeta_score(
            y_test, predictions, beta=2,
            zero_division=0
        ),
    })

    print("Selected threshold:", round(threshold, 3))
    print("Inner training F2:", round(inner_f2, 4))
    print("Held-out precision:", round(
        fold_metrics[-1]["precision"], 4
    ))
    print("Held-out recall:", round(
        fold_metrics[-1]["recall"], 4
    ))

print("\nFINAL POOLED OUT-OF-FOLD RESULTS")

print(classification_report(
    y,
    oof_predictions,
    target_names=["No future R2", "Future R2"],
    zero_division=0
))

print("Confusion matrix:")
print(confusion_matrix(y, oof_predictions))

print(
    "PR-AUC:",
    round(
        average_precision_score(
            y, oof_probabilities
        ),
        4
    )
)

print(
    "Macro F1:",
    round(
        f1_score(
            y, oof_predictions,
            average="macro",
            zero_division=0
        ),
        4
    )
)

fold_df = pd.DataFrame(fold_metrics)

fold_df.to_csv(
    OUTPUT / "shipment_threshold_metrics.csv",
    index=False
)

pd.DataFrame({
    "shipment_id": groups,
    "Time": df["Time"],
    "actual": y,
    "predicted": oof_predictions,
    "probability": oof_probabilities,
}).to_csv(
    OUTPUT / "threshold_oof_predictions.csv",
    index=False
)

print("\nSHIPMENT-WISE RESULTS")
print(fold_df.round(4).to_string(index=False))

print("\nSaved results to:", OUTPUT)
