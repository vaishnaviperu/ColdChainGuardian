
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day9_permutation_importance")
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

N_REPEATS = 10


def create_models():
    return {
        "Logistic Regression": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                class_weight="balanced",
                max_iter=5000,
                random_state=42,
            )),
        ]),

        "Random Forest": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestClassifier(
                n_estimators=400,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
                min_samples_leaf=2,
            )),
        ]),

        "Extra Trees": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", ExtraTreesClassifier(
                n_estimators=400,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1,
                min_samples_leaf=2,
            )),
        ]),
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

    shipments = sorted(df[SHIPMENT].unique())

    print(f"Rows: {len(df)}")
    print(f"Shipments: {shipments}")
    print(f"Features: {len(FEATURES)}")
    print(f"Permutation repeats: {N_REPEATS}")

    records = []

    for model_name, prototype in create_models().items():
        print(f"\n{'=' * 70}")
        print(f"MODEL: {model_name}")
        print("=" * 70)

        for fold_number, held_out in enumerate(shipments):
            train = df[df[SHIPMENT] != held_out]
            test = df[df[SHIPMENT] == held_out]

            X_train = train[FEATURES]
            y_train = train[TARGET]
            X_test = test[FEATURES]
            y_test = test[TARGET]

            if y_train.nunique() < 2 or y_test.nunique() < 2:
                print(f"Skipping {held_out}: only one class present.")
                continue

            model = prototype
            model.fit(X_train, y_train)

            probabilities = model.predict_proba(X_test)[:, 1]
            baseline_ap = average_precision_score(
                y_test, probabilities
            )

            result = permutation_importance(
                model,
                X_test,
                y_test,
                scoring="average_precision",
                n_repeats=N_REPEATS,
                random_state=42 + fold_number,
                n_jobs=-1,
            )

            for i, feature in enumerate(FEATURES):
                records.append({
                    "model": model_name,
                    "held_out_shipment": held_out,
                    "feature": feature,
                    "baseline_average_precision": baseline_ap,
                    "importance_mean": result.importances_mean[i],
                    "importance_std": result.importances_std[i],
                })

            print(
                f"Held out {held_out}: "
                f"baseline PR-AUC={baseline_ap:.4f}"
            )

    fold_df = pd.DataFrame(records)

    fold_df.to_csv(
        OUTPUT_DIR / "day9_fold_permutation_importance.csv",
        index=False,
    )

    summary = (
        fold_df.groupby(["model", "feature"])
        .agg(
            mean_importance=("importance_mean", "mean"),
            std_across_shipments=("importance_mean", "std"),
            mean_permutation_std=("importance_std", "mean"),
            positive_folds=(
                "importance_mean",
                lambda x: int((x > 0).sum()),
            ),
            total_folds=("importance_mean", "count"),
        )
        .reset_index()
    )

    summary["rank"] = (
        summary.groupby("model")["mean_importance"]
        .rank(method="min", ascending=False)
    )

    summary = summary.sort_values(["model", "rank"])

    summary.to_csv(
        OUTPUT_DIR / "day9_permutation_importance_summary.csv",
        index=False,
    )

    print("\n" + "=" * 80)
    print("DAY 9: TOP 10 HELD-OUT PERMUTATION FEATURES")
    print("=" * 80)

    for model_name in summary["model"].unique():
        print(f"\n{model_name}")

        model_summary = summary[
            summary["model"] == model_name
        ].head(10)

        print(
            model_summary[
                [
                    "feature",
                    "mean_importance",
                    "std_across_shipments",
                    "positive_folds",
                    "total_folds",
                    "rank",
                ]
            ].round(4).to_string(index=False)
        )

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

