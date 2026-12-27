"""Day 7: train and evaluate baseline anomaly classifiers.

The target is anomaly_label (normal vs non-normal synthetic scenario).
Target and metadata columns are deliberately excluded from model features.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "temperature_c",
    "ambient_temperature_c",
    "cooling_on",
    "door_open",
    "temperature_rate_c_per_min",
    "rolling_mean_3",
    "rolling_std_3",
]
TARGET_COLUMN = "anomaly_label"
REQUIRED_COLUMNS = set(FEATURE_COLUMNS + [TARGET_COLUMN, "split"])


def _metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(
            y_true, y_pred, average="macro", zero_division=0
        )),
        "recall_macro": float(recall_score(
            y_true, y_pred, average="macro", zero_division=0
        )),
        "f1_macro": float(f1_score(
            y_true, y_pred, average="macro", zero_division=0
        )),
    }


def train_and_evaluate(input_csv: str | Path, output_dir: str | Path, seed: int = 42):
    data = pd.read_csv(input_csv)
    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(f"Prepared dataset is missing columns: {sorted(missing)}")

    if data[FEATURE_COLUMNS + [TARGET_COLUMN]].isna().any().any():
        raise ValueError("Missing values found in model features or target.")

    train = data[data["split"] == "train"].copy()
    validation = data[data["split"] == "validation"].copy()
    test = data[data["split"] == "test"].copy()
    if train.empty or validation.empty or test.empty:
        raise ValueError("Train, validation, and test splits must all contain rows.")

    for split_name, split in (("train", train), ("validation", validation), ("test", test)):
        if split[TARGET_COLUMN].nunique() < 2:
            raise ValueError(f"{split_name} split must contain both target classes.")

    X_train, y_train = train[FEATURE_COLUMNS], train[TARGET_COLUMN].astype(int)
    X_val, y_val = validation[FEATURE_COLUMNS], validation[TARGET_COLUMN].astype(int)
    X_test, y_test = test[FEATURE_COLUMNS], test[TARGET_COLUMN].astype(int)

    candidates = {
        "dummy": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                max_iter=1000, class_weight="balanced", random_state=seed
            )),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=250,
            max_depth=10,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=seed,
            n_jobs=-1,
        ),
    }

    validation_results = {}
    fitted = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        val_predictions = model.predict(X_val)
        validation_results[name] = _metrics(y_val, val_predictions)
        fitted[name] = model

    # Select model using validation macro-F1 only; test set remains untouched
    # until the selected model has been chosen.
    selected_name = max(
        validation_results,
        key=lambda name: validation_results[name]["f1_macro"]
    )
    selected_model = fitted[selected_name]
    test_predictions = selected_model.predict(X_test)
    test_metrics = _metrics(y_test, test_predictions)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    comparison = pd.DataFrame([
        {"model": name, **metrics}
        for name, metrics in validation_results.items()
    ]).sort_values("f1_macro", ascending=False)
    comparison.to_csv(out / "day7_validation_model_comparison.csv", index=False)

    report = classification_report(
        y_test, test_predictions, labels=[0, 1],
        target_names=["normal", "anomaly"], output_dict=True, zero_division=0
    )
    pd.DataFrame(report).transpose().to_csv(out / "day7_test_classification_report.csv")

    cm = confusion_matrix(y_test, test_predictions, labels=[0, 1])
    pd.DataFrame(
        cm,
        index=["actual_normal", "actual_anomaly"],
        columns=["predicted_normal", "predicted_anomaly"],
    ).to_csv(out / "day7_test_confusion_matrix.csv")

    predictions = test[["episode_id", "time_min", "scenario_label"]].copy()
    predictions["actual_anomaly_label"] = y_test.to_numpy()
    predictions["predicted_anomaly_label"] = test_predictions.astype(int)
    predictions.to_csv(out / "day7_test_predictions.csv", index=False)

    joblib.dump(selected_model, out / "day7_baseline_model.joblib")

    summary = {
        "target": TARGET_COLUMN,
        "features": FEATURE_COLUMNS,
        "selected_model": selected_name,
        "selection_metric": "validation_macro_f1",
        "validation_metrics": validation_results,
        "test_metrics": test_metrics,
        "row_counts": {
            "train": int(len(train)),
            "validation": int(len(validation)),
            "test": int(len(test)),
        },
        "warning": (
            "Synthetic educational benchmark only. The generated episodes are "
            "not independent real-world deployments; results do not establish "
            "real-world fault detection or pharmaceutical product stability."
        ),
    }
    with open(out / "day7_metrics.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Plot confusion matrix.
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    image = ax.imshow(cm)
    ax.set_xticks([0, 1], labels=["Normal", "Anomaly"])
    ax.set_yticks([0, 1], labels=["Normal", "Anomaly"])
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("Actual label")
    ax.set_title(f"Test confusion matrix — {selected_name}")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(out / "day7_test_confusion_matrix.png", dpi=150)
    plt.close(fig)

    return summary


def main():
    parser = argparse.ArgumentParser(description="Train ColdChain Guardian Day 7 baselines")
    parser.add_argument("--input", default="outputs/day6/day6_dataset_with_splits.csv")
    parser.add_argument("--output-dir", default="outputs/day7")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    result = train_and_evaluate(args.input, args.output_dir, seed=args.seed)
    print("=== ColdChain Guardian: Day 7 baseline training complete ===")
    print(f"Target: {result['target']}")
    print(f"Selected model: {result['selected_model']}")
    print("\nValidation model comparison:")
    for name, metrics in result["validation_metrics"].items():
        print(
            f"- {name}: accuracy={metrics['accuracy']:.3f}, "
            f"macro-F1={metrics['f1_macro']:.3f}"
        )
    print("\nHeld-out test metrics:")
    for metric, value in result["test_metrics"].items():
        print(f"- {metric}: {value:.3f}")
    print("\nSaved model and reports under outputs/day7/")


if __name__ == "__main__":
    main()
