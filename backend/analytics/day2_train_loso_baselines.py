
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DATA = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT = Path("outputs/day2_loso")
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

models = {
    "Dummy": DummyClassifier(strategy="most_frequent"),

    "Logistic Regression": Pipeline([
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(
            class_weight="balanced",
            max_iter=3000,
            random_state=42
        ))
    ]),

    "Random Forest": RandomForestClassifier(
        n_estimators=400,
        min_samples_leaf=3,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1
    )
}

all_results = []
fold_results = []

shipments = sorted(groups.unique())

print("LEAVE-ONE-SHIPMENT-OUT VALIDATION")
print("Shipments:", shipments)
print("Rows:", len(df))
print("Features:", len(FEATURES))

for model_name, model in models.items():

    predictions = np.zeros(len(df), dtype=int)
    probabilities = np.zeros(len(df), dtype=float)

    print(f"\nTRAINING: {model_name}")

    for shipment in shipments:

        test_mask = groups == shipment
        train_mask = ~test_mask

        X_train = X.loc[train_mask]
        X_test = X.loc[test_mask]

        y_train = y.loc[train_mask]
        y_test = y.loc[test_mask]

        model.fit(X_train, y_train)

        pred = model.predict(X_test)
        prob = model.predict_proba(X_test)[:, 1]

        predictions[test_mask.to_numpy()] = pred
        probabilities[test_mask.to_numpy()] = prob

        fold_results.append({
            "model": model_name,
            "held_out_shipment": shipment,
            "rows": len(y_test),
            "positives": int(y_test.sum()),
            "macro_f1": f1_score(
                y_test, pred, average="macro",
                zero_division=0
            ),
            "positive_precision": precision_score(
                y_test, pred, zero_division=0
            ),
            "positive_recall": recall_score(
                y_test, pred, zero_division=0
            ),
            "positive_f1": f1_score(
                y_test, pred, zero_division=0
            ),
            "pr_auc": average_precision_score(
                y_test, prob
            ),
        })

        print(
            f"  {shipment}: "
            f"macro-F1={fold_results[-1]['macro_f1']:.4f}, "
            f"positive recall={fold_results[-1]['positive_recall']:.4f}"
        )

    print("\nPOOLED OUT-OF-FOLD RESULTS")

    print(classification_report(
        y,
        predictions,
        target_names=["No future R2", "Future R2"],
        zero_division=0
    ))

    print("Confusion matrix:")
    print(confusion_matrix(y, predictions))

    all_results.append({
        "model": model_name,
        "accuracy": accuracy_score(y, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y, predictions
        ),
        "macro_f1": f1_score(
            y, predictions, average="macro",
            zero_division=0
        ),
        "positive_precision": precision_score(
            y, predictions, zero_division=0
        ),
        "positive_recall": recall_score(
            y, predictions, zero_division=0
        ),
        "positive_f1": f1_score(
            y, predictions, zero_division=0
        ),
        "pr_auc": average_precision_score(y, probabilities),
    })

    prediction_file = OUTPUT / (
        model_name.lower().replace(" ", "_")
        + "_oof_predictions.csv"
    )

    pd.DataFrame({
        "shipment_id": groups,
        "Time": df["Time"],
        "actual": y,
        "predicted": predictions,
        "probability": probabilities,
    }).to_csv(prediction_file, index=False)

summary = pd.DataFrame(all_results)
fold_summary = pd.DataFrame(fold_results)

summary.to_csv(OUTPUT / "model_comparison.csv", index=False)
fold_summary.to_csv(OUTPUT / "shipment_fold_metrics.csv", index=False)

print("\nFINAL MODEL COMPARISON")
print(summary.round(4).to_string(index=False))

print("\nSHIPMENT-WISE METRICS")
print(fold_summary.round(4).to_string(index=False))

print("\nSaved results to:", OUTPUT)
