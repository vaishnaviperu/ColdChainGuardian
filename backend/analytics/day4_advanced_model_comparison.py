from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight


DATA = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT = Path("outputs/day4_advanced_loso")
OUTPUT.mkdir(parents=True, exist_ok=True)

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


def build_models():
    return {
        "Dummy": DummyClassifier(strategy="most_frequent"),

        "Logistic Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                class_weight="balanced",
                max_iter=3000,
                random_state=42,
            )),
        ]),

        "Random Forest": RandomForestClassifier(
            n_estimators=400,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),

        "Extra Trees": ExtraTreesClassifier(
            n_estimators=500,
            min_samples_leaf=3,
            max_features="sqrt",
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),

        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=200,
            learning_rate=0.05,
            max_leaf_nodes=15,
            l2_regularization=1.0,
            random_state=42,
        ),
    }


def calculate_metrics(y_true, predictions, probabilities):
    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    return {
        "accuracy": accuracy_score(y_true, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_true, predictions
        ),
        "macro_f1": f1_score(
            y_true, predictions, average="macro",
            zero_division=0,
        ),
        "positive_precision": precision_score(
            y_true, predictions, zero_division=0
        ),
        "positive_recall": recall_score(
            y_true, predictions, zero_division=0
        ),
        "positive_f1": f1_score(
            y_true, predictions, zero_division=0
        ),
        "pr_auc": average_precision_score(
            y_true, probabilities
        ),
        "specificity": tn / (tn + fp) if (tn + fp) else 0,
        "mcc": matthews_corrcoef(y_true, predictions),
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp,
    }


def main():
    df = pd.read_csv(DATA)

    required = FEATURES + [
        "shipment_id", "Time", "target", "is_trainable"
    ]

    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if not df["is_trainable"].astype(bool).all():
        raise ValueError(
            "Non-trainable rows detected. Investigate before training."
        )

    if df[FEATURES].isna().any().any():
        raise ValueError("Missing feature values detected.")

    X = df[FEATURES].astype(float)
    y = df["target"].astype(int)
    groups = df["shipment_id"]

    if set(y.unique()) != {0, 1}:
        raise ValueError("Expected both target classes.")

    shipments = sorted(groups.unique())

    print("=" * 65)
    print("DAY 4: ADVANCED MODEL COMPARISON")
    print("=" * 65)
    print("Dataset shape:", df.shape)
    print("Features:", len(FEATURES))
    print("Shipments:", shipments)
    print("Positive prevalence:", round(y.mean(), 4))
    print("Validation: Leave-One-Shipment-Out")
    print("Threshold: 0.50 for all models")
    print()

    all_summary = []
    all_folds = []

    for model_name, base_model in build_models().items():
        print(f"\nTRAINING: {model_name}")

        oof_predictions = np.zeros(len(df), dtype=int)
        oof_probabilities = np.zeros(len(df), dtype=float)
        assigned = np.zeros(len(df), dtype=bool)

        for shipment in shipments:
            test_mask = (groups == shipment).to_numpy()
            train_mask = ~test_mask

            X_train = X.iloc[np.where(train_mask)[0]]
            X_test = X.iloc[np.where(test_mask)[0]]
            y_train = y.iloc[np.where(train_mask)[0]]
            y_test = y.iloc[np.where(test_mask)[0]]

            model = clone(base_model)

            if model_name == "HistGradientBoosting":
                weights = compute_sample_weight(
                    class_weight="balanced",
                    y=y_train,
                )
                model.fit(
                    X_train,
                    y_train,
                    sample_weight=weights,
                )
            else:
                model.fit(X_train, y_train)

            predictions = model.predict(X_test)
            probabilities = model.predict_proba(X_test)[:, 1]

            positions = np.where(test_mask)[0]
            oof_predictions[positions] = predictions
            oof_probabilities[positions] = probabilities
            assigned[positions] = True

            fold_metrics = calculate_metrics(
                y_test, predictions, probabilities
            )

            all_folds.append({
                "model": model_name,
                "held_out_shipment": shipment,
                "rows": len(y_test),
                "positives": int(y_test.sum()),
                **fold_metrics,
            })

            print(
                f"  {shipment}: "
                f"F1={fold_metrics['macro_f1']:.4f}, "
                f"Recall={fold_metrics['positive_recall']:.4f}, "
                f"PR-AUC={fold_metrics['pr_auc']:.4f}"
            )

        if not assigned.all():
            raise RuntimeError("Some rows lack out-of-fold predictions.")

        metrics = calculate_metrics(
            y, oof_predictions, oof_probabilities
        )

        all_summary.append({
            "model": model_name,
            **metrics,
        })

        prediction_output = pd.DataFrame({
            "shipment_id": groups,
            "Time": df["Time"],
            "actual": y,
            "predicted": oof_predictions,
            "probability": oof_probabilities,
        })

        filename = (
            model_name.lower()
            .replace(" ", "_")
            .replace("-", "_")
            + "_oof_predictions.csv"
        )

        prediction_output.to_csv(
            OUTPUT / filename,
            index=False,
        )

        print("\nPooled out-of-fold results:")
        print(pd.Series(metrics).round(4).to_string())

    summary = pd.DataFrame(all_summary).sort_values(
        ["macro_f1", "pr_auc"],
        ascending=False,
    )

    folds = pd.DataFrame(all_folds)

    summary.to_csv(
        OUTPUT / "advanced_model_comparison.csv",
        index=False,
    )
    folds.to_csv(
        OUTPUT / "shipment_fold_metrics.csv",
        index=False,
    )

    print("\n" + "=" * 65)
    print("FINAL MODEL COMPARISON")
    print("=" * 65)
    print(summary.round(4).to_string(index=False))

    print("\nSaved results to:", OUTPUT)


if __name__ == "__main__":
    main()
