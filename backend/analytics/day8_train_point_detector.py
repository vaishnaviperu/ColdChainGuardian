"""Train baseline classifiers for point-level temperature anomaly detection."""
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
    accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_score, recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "temperature_c",
    "ambient_temperature_c",
    "cooling_on",
    "door_open",
    "temperature_rate_c_per_min",
    "rolling_mean_3",
    "rolling_std_3",
]
TARGET = "point_anomaly_label"


def _scores(y_true, y_pred):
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


def train_point_detector(input_csv: str | Path, output_dir: str | Path, seed: int = 42):
    data = pd.read_csv(input_csv)
    required = set(FEATURES + [TARGET, "split", "episode_id", "scenario_label"])
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Dataset missing columns: {sorted(missing)}")
    if data[FEATURES + [TARGET]].isna().any().any():
        raise ValueError("Missing values in features or target.")

    # Enforce episode-level separation at training time as a safety check.
    episode_sets = {
        name: set(data.loc[data["split"] == name, "episode_id"])
        for name in ("train", "validation", "test")
    }
    if not all(episode_sets.values()):
        raise ValueError("Train, validation and test must all contain episodes.")
    if (episode_sets["train"] & episode_sets["validation"]
        or episode_sets["train"] & episode_sets["test"]
        or episode_sets["validation"] & episode_sets["test"]):
        raise ValueError("Episode leakage detected: an episode appears in multiple splits.")

    train = data[data["split"] == "train"]
    validation = data[data["split"] == "validation"]
    test = data[data["split"] == "test"]
    for name, subset in (("train", train), ("validation", validation), ("test", test)):
        if subset[TARGET].nunique() < 2:
            raise ValueError(f"{name} split must contain both point-level classes.")

    models = {
        "dummy": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                max_iter=1200, class_weight="balanced", random_state=seed
            )),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=12, min_samples_leaf=2,
            class_weight="balanced", random_state=seed, n_jobs=-1,
        ),
    }
    results = {}
    fitted = {}
    for name, model in models.items():
        model.fit(train[FEATURES], train[TARGET].astype(int))
        pred = model.predict(validation[FEATURES])
        results[name] = _scores(validation[TARGET].astype(int), pred)
        fitted[name] = model

    selected = max(results, key=lambda name: results[name]["f1_macro"])
    model = fitted[selected]
    y_test = test[TARGET].astype(int)
    predictions = model.predict(test[FEATURES])
    test_scores = _scores(y_test, predictions)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"model": k, **v} for k, v in results.items()]) \
        .sort_values("f1_macro", ascending=False) \
        .to_csv(out / "day8_validation_comparison.csv", index=False)

    report = classification_report(
        y_test, predictions, labels=[0, 1],
        target_names=["normal_reading", "point_anomaly"],
        output_dict=True, zero_division=0
    )
    pd.DataFrame(report).transpose().to_csv(out / "day8_test_classification_report.csv")
    cm = confusion_matrix(y_test, predictions, labels=[0, 1])
    pd.DataFrame(
        cm,
        index=["actual_normal_reading", "actual_point_anomaly"],
        columns=["predicted_normal_reading", "predicted_point_anomaly"],
    ).to_csv(out / "day8_test_confusion_matrix.csv")

    pred_file = test[["episode_id", "time_min", "scenario_label"]].copy()
    pred_file["actual_point_anomaly"] = y_test.to_numpy()
    pred_file["predicted_point_anomaly"] = predictions.astype(int)
    pred_file.to_csv(out / "day8_test_predictions.csv", index=False)

    joblib.dump(model, out / "day8_point_anomaly_model.joblib")
    summary = {
        "target": TARGET,
        "features": FEATURES,
        "selected_model": selected,
        "selection_metric": "validation_macro_f1",
        "validation_metrics": results,
        "test_metrics": test_scores,
        "episode_counts": {
            split: int(data.loc[data["split"] == split, "episode_id"].nunique())
            for split in ("train", "validation", "test")
        },
        "test_rows": int(len(test)),
        "caution": (
            "Synthetic proof-of-concept only. The point label combines "
            "configured temperature excursions and injected sensor spikes. "
            "It does not diagnose root cause or establish product damage."
        ),
    }
    (out / "day8_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    image = ax.imshow(cm)
    ax.set_xticks([0, 1], labels=["Normal", "Point anomaly"])
    ax.set_yticks([0, 1], labels=["Normal", "Point anomaly"])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(f"Day 8 test confusion matrix — {selected}")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(out / "day8_test_confusion_matrix.png", dpi=150)
    plt.close(fig)

    return summary


def main():
    parser = argparse.ArgumentParser(description="Train Day 8 point anomaly detector")
    parser.add_argument("--input", default="outputs/day8_episode_split_dataset.csv")
    parser.add_argument("--output-dir", default="outputs/day8_model")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = train_point_detector(args.input, args.output_dir, args.seed)

    print("=== ColdChain Guardian: Day 8 point detector complete ===")
    print(f"Selected model: {result['selected_model']}")
    print(f"Test rows: {result['test_rows']}")
    print("Test metrics:")
    for key, value in result["test_metrics"].items():
        print(f"- {key}: {value:.4f}")
    print(f"Reports and model saved under: {args.output_dir}")


if __name__ == "__main__":
    main()
