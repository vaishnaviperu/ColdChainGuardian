
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


DATA_FILE = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT_DIR = Path("outputs/day8_explainability")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_CANDIDATES = [
    "y_next_120_R2",
    "target",
    "label",
]

SHIPMENT_CANDIDATES = [
    "shipment_id",
    "shipment",
    "Shipment",
]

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


def find_column(df, candidates, description):
    for column in candidates:
        if column in df.columns:
            return column

    raise ValueError(
        f"Could not find {description} column. "
        f"Tried {candidates}. Available columns: "
        f"{df.columns.tolist()}"
    )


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


def extract_importance(name, pipeline):
    model = pipeline.named_steps["model"]

    if name == "Logistic Regression":
        # Absolute coefficients show association strength,
        # not causal effects.
        values = np.abs(model.coef_[0])
        method = "absolute_standardized_coefficient"
    else:
        # Tree impurity importance can favour some feature types.
        values = model.feature_importances_
        method = "tree_impurity_importance"

    return values, method


def main():
    print("Loading real-data early-warning cohort...")
    df = pd.read_csv(DATA_FILE)

    target_col = find_column(
        df, TARGET_CANDIDATES, "target"
    )
    shipment_col = find_column(
        df, SHIPMENT_CANDIDATES, "shipment"
    )

    missing_features = [
        feature for feature in FEATURES
        if feature not in df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing expected features: {missing_features}"
        )

    df = df.dropna(subset=[target_col, shipment_col]).copy()
    df[target_col] = pd.to_numeric(
        df[target_col], errors="coerce"
    )
    df = df.dropna(subset=[target_col])
    df[target_col] = df[target_col].astype(int)

    if not set(df[target_col].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only 0 and 1.")

    shipments = sorted(df[shipment_col].unique())

    print(f"Rows: {len(df)}")
    print(f"Shipments: {shipments}")
    print(f"Features: {len(FEATURES)}")
    print(f"Target distribution:\n{df[target_col].value_counts()}")

    fold_records = []
    model_summaries = []

    for model_name, prototype in create_models().items():
        print(f"\n{'=' * 65}")
        print(f"MODEL: {model_name}")
        print("=" * 65)

        for held_out in shipments:
            train = df[df[shipment_col] != held_out]
            test = df[df[shipment_col] == held_out]

            X_train = train[FEATURES]
            y_train = train[target_col]
            X_test = test[FEATURES]
            y_test = test[target_col]

            if y_train.nunique() < 2:
                print(
                    f"Skipping {held_out}: training data "
                    "contains only one target class."
                )
                continue

            model = prototype
            model.fit(X_train, y_train)

            values, method = extract_importance(
                model_name, model
            )

            for feature, importance in zip(FEATURES, values):
                fold_records.append({
                    "model": model_name,
                    "held_out_shipment": held_out,
                    "feature": feature,
                    "importance": float(importance),
                    "method": method,
                })

            print(
                f"Held out {held_out}: "
                f"train={len(train)}, test={len(test)}"
            )

    fold_df = pd.DataFrame(fold_records)

    fold_df.to_csv(
        OUTPUT_DIR / "day8_fold_feature_importance.csv",
        index=False,
    )

    summary = (
        fold_df.groupby(["model", "feature"])["importance"]
        .agg(["mean", "std", "median"])
        .reset_index()
    )

    summary["rank"] = (
        summary.groupby("model")["mean"]
        .rank(method="min", ascending=False)
    )

    summary = summary.sort_values(
        ["model", "rank"]
    )

    summary.to_csv(
        OUTPUT_DIR / "day8_feature_importance_summary.csv",
        index=False,
    )

    print("\n" + "=" * 75)
    print("DAY 8: TOP 10 FEATURES BY MODEL")
    print("=" * 75)

    for model_name in summary["model"].unique():
        print(f"\n{model_name}")
        print(
            summary[summary["model"] == model_name]
            [["feature", "mean", "std", "rank"]]
            .head(10)
            .round(4)
            .to_string(index=False)
        )

    print("\nSaved results to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()

