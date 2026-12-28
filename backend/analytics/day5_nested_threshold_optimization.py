
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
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


DATA = Path("data/processed/day2_early_warning_cohort.csv")
OUTPUT = Path("outputs/day5_nested_threshold")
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

BETA = 2
THRESHOLDS = np.round(np.arange(0.05, 0.951, 0.01), 2)


def build_models():
    return {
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
    }


def choose_threshold(y_true, probabilities):
    scores = []

    for threshold in THRESHOLDS:
        predictions = (probabilities >= threshold).astype(int)

        score = fbeta_score(
            y_true,
            predictions,
            beta=BETA,
            zero_division=0,
        )

        precision = precision_score(
            y_true,
            predictions,
            zero_division=0,
        )

        scores.append((score, precision, threshold))

    # Maximise F2; break ties using higher precision.
    best = max(scores, key=lambda item: (item[0], item[1], item[2]))

    return best[2], best[0], best[1]


def get_metrics(y_true, predictions, probabilities):
    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    return {
        "accuracy": accuracy_score(y_true, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_true, predictions
        ),
        "macro_f1": f1_score(
            y_true, predictions,
            average="macro",
            zero_division=0,
        ),
        "precision": precision_score(
            y_true, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_true, predictions, zero_division=0
        ),
        "positive_f1": f1_score(
            y_true, predictions, zero_division=0
        ),
        "f2": fbeta_score(
            y_true, predictions,
            beta=BETA,
            zero_division=0,
        ),
        "pr_auc": average_precision_score(
            y_true, probabilities
        ),
        "specificity": tn / (tn + fp) if tn + fp else 0,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def inner_loso_threshold(model_template, X, y, groups):
    """Generate inner out-of-fold probabilities using training shipments only."""

    probabilities = np.zeros(len(y), dtype=float)
    assigned = np.zeros(len(y), dtype=bool)

    inner_shipments = sorted(groups.unique())

    for shipment in inner_shipments:
        validation_mask = (groups == shipment).to_numpy()
        training_mask = ~validation_mask

        train_positions = np.where(training_mask)[0]
        validation_positions = np.where(validation_mask)[0]

        model = clone(model_template)

        model.fit(
            X.iloc[train_positions],
            y.iloc[train_positions],
        )

        probabilities[validation_positions] = (
            model.predict_proba(X.iloc[validation_positions])[:, 1]
        )

        assigned[validation_positions] = True

    if not assigned.all():
        raise RuntimeError("Inner validation predictions are incomplete.")

    threshold, best_f2, best_precision = choose_threshold(
        y.to_numpy(),
        probabilities,
    )

    return threshold, best_f2, best_precision


def main():
    df = pd.read_csv(DATA)

    required = FEATURES + [
        "shipment_id",
        "Time",
        "target",
        "is_trainable",
    ]

    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if not df["is_trainable"].astype(bool).all():
        raise ValueError("Non-trainable observations detected.")

    if df[FEATURES].isna().any().any():
        raise ValueError("Missing feature values detected.")

    X = df[FEATURES].astype(float)
    y = df["target"].astype(int)
    groups = df["shipment_id"]

    shipments = sorted(groups.unique())

    if len(shipments) < 3:
        raise ValueError("Insufficient shipments for nested LOSO.")

    print("=" * 70)
    print("DAY 5: NESTED THRESHOLD OPTIMISATION")
    print("=" * 70)
    print("Rows:", len(df))
    print("Features:", len(FEATURES))
    print("Shipments:", shipments)
    print("Positive prevalence:", round(y.mean(), 4))
    print("Threshold selection: Inner LOSO, F2 maximisation")
    print("Outer evaluation: Held-out shipment")
    print()

    summaries = []
    fold_results = []

    for model_name, model_template in build_models().items():
        print("\n" + "-" * 60)
        print("MODEL:", model_name)
        print("-" * 60)

        tuned_predictions = np.zeros(len(df), dtype=int)
        fixed_predictions = np.zeros(len(df), dtype=int)
        probabilities = np.zeros(len(df), dtype=float)
        selected_thresholds = np.zeros(len(df), dtype=float)

        for outer_shipment in shipments:
            outer_test_mask = (groups == outer_shipment).to_numpy()
            outer_train_mask = ~outer_test_mask

            train_positions = np.where(outer_train_mask)[0]
            test_positions = np.where(outer_test_mask)[0]

            X_train = X.iloc[train_positions]
            y_train = y.iloc[train_positions]
            train_groups = groups.iloc[train_positions]

            X_test = X.iloc[test_positions]
            y_test = y.iloc[test_positions]

            # Threshold selection uses only the five outer-training shipments.
            threshold, inner_f2, inner_precision = inner_loso_threshold(
                model_template,
                X_train.reset_index(drop=True),
                y_train.reset_index(drop=True),
                train_groups.reset_index(drop=True),
            )

            # Refit on all five outer-training shipments.
            final_model = clone(model_template)
            final_model.fit(X_train, y_train)

            test_probabilities = final_model.predict_proba(X_test)[:, 1]

            fixed_pred = (test_probabilities >= 0.50).astype(int)
            tuned_pred = (test_probabilities >= threshold).astype(int)

            fixed_predictions[test_positions] = fixed_pred
            tuned_predictions[test_positions] = tuned_pred
            probabilities[test_positions] = test_probabilities
            selected_thresholds[test_positions] = threshold

            tuned_metrics = get_metrics(
                y_test, tuned_pred, test_probabilities
            )

            fixed_metrics = get_metrics(
                y_test, fixed_pred, test_probabilities
            )

            fold_results.append({
                "model": model_name,
                "held_out_shipment": outer_shipment,
                "selected_threshold": threshold,
                "inner_best_f2": inner_f2,
                "inner_precision": inner_precision,
                "test_rows": len(y_test),
                "test_positives": int(y_test.sum()),
                "fixed_0_5_recall": fixed_metrics["recall"],
                "tuned_recall": tuned_metrics["recall"],
                "fixed_0_5_macro_f1": fixed_metrics["macro_f1"],
                "tuned_macro_f1": tuned_metrics["macro_f1"],
                "tuned_precision": tuned_metrics["precision"],
                "tuned_f2": tuned_metrics["f2"],
                "tuned_false_positives": tuned_metrics["fp"],
                "tuned_false_negatives": tuned_metrics["fn"],
            })

            print(
                f"{outer_shipment}: "
                f"threshold={threshold:.2f}, "
                f"inner F2={inner_f2:.3f}, "
                f"test recall={tuned_metrics['recall']:.3f}, "
                f"test precision={tuned_metrics['precision']:.3f}"
            )

        fixed_metrics = get_metrics(y, fixed_predictions, probabilities)
        tuned_metrics = get_metrics(y, tuned_predictions, probabilities)

        summaries.append({
            "model": model_name,
            "fixed_0_5": fixed_metrics,
            "nested_tuned": tuned_metrics,
            "mean_selected_threshold": np.mean([
                row["selected_threshold"]
                for row in fold_results
                if row["model"] == model_name
            ]),
        })

        prediction_output = pd.DataFrame({
            "shipment_id": groups,
            "Time": df["Time"],
            "actual": y,
            "probability": probabilities,
            "fixed_threshold": 0.50,
            "fixed_prediction": fixed_predictions,
            "selected_threshold": selected_thresholds,
            "tuned_prediction": tuned_predictions,
        })

        filename = (
            model_name.lower().replace(" ", "_")
            + "_nested_oof_predictions.csv"
        )

        prediction_output.to_csv(
            OUTPUT / filename,
            index=False,
        )

        print("\nFixed 0.50 threshold:")
        print(pd.Series(fixed_metrics).round(4).to_string())

        print("\nNested tuned threshold:")
        print(pd.Series(tuned_metrics).round(4).to_string())

    # Save a readable comparison table.
    comparison_rows = []

    for item in summaries:
        for strategy in ["fixed_0_5", "nested_tuned"]:
            comparison_rows.append({
                "model": item["model"],
                "strategy": strategy,
                **item[strategy],
                "mean_selected_threshold": (
                    item["mean_selected_threshold"]
                    if strategy == "nested_tuned"
                    else 0.50
                ),
            })

    comparison = pd.DataFrame(comparison_rows)
    folds = pd.DataFrame(fold_results)

    comparison.to_csv(
        OUTPUT / "nested_threshold_comparison.csv",
        index=False,
    )

    folds.to_csv(
        OUTPUT / "shipment_threshold_metrics.csv",
        index=False,
    )

    print("\n" + "=" * 70)
    print("FINAL DAY 5 COMPARISON")
    print("=" * 70)

    display_columns = [
        "model",
        "strategy",
        "accuracy",
        "balanced_accuracy",
        "macro_f1",
        "precision",
        "recall",
        "positive_f1",
        "f2",
        "pr_auc",
        "specificity",
        "fp",
        "fn",
        "mean_selected_threshold",
    ]

    print(
        comparison[display_columns]
        .round(4)
        .to_string(index=False)
    )

    print("\nSHIPMENT-WISE THRESHOLDS")
    print(
        folds[
            [
                "model",
                "held_out_shipment",
                "selected_threshold",
                "inner_best_f2",
                "tuned_recall",
                "tuned_precision",
                "tuned_false_positives",
                "tuned_false_negatives",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nSaved results to:", OUTPUT)


if __name__ == "__main__":
    main()

