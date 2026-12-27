"""Day 9: model explainability and error analysis for ColdChain Guardian.

This module trains a reproducible Random Forest on the Day 8 episode-level
split dataset, evaluates only the held-out test episodes, and exports:
- permutation and native feature importance
- classification report and confusion matrix
- false-positive / false-negative case tables
- per-scenario test metrics
- per-episode test metrics

The script accepts column aliases to tolerate small naming differences in
Day 8 dataset versions. It never uses episode identifiers or injected-fault
metadata as model features.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_score, recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

TARGET_CANDIDATES = ["point_anomaly_label", "anomaly_label"]
SPLIT_CANDIDATES = ["split", "data_split", "dataset_split", "subset"]
EPISODE_CANDIDATES = ["episode_id", "episode", "scenario_episode_id"]
SCENARIO_CANDIDATES = ["scenario_label", "scenario", "fault_type"]
FEATURE_ALIASES = {
    "temperature": [
        "temperature", "temp", "temperature_c", "temp_c"
    ],
    "ambient_temperature": [
        "ambient_temperature", "ambient", "ambient_temp",
        "ambient_temperature_c"
    ],
    "cooling_on": [
        "cooling_on", "cooling", "refrigeration_on"
    ],
    "door_open": [
        "door_open", "door", "door_open_flag"
    ],
    "temperature_rate": [
        "temperature_rate", "temp_rate",
        "temperature_change_rate", "temperature_rate_c_per_min"
    ],
    "rolling_mean": [
        "rolling_mean", "rolling_temp_mean",
        "temp_rolling_mean", "rolling_mean_3"
    ],
    "rolling_std": [
        "rolling_std", "rolling_temp_std",
        "temp_rolling_std", "rolling_std_3"
    ],
}
FORBIDDEN_FEATURE_TOKENS = (
    "label", "target", "episode", "scenario", "split", "injected",
    "fault", "anomaly", "excursion", "asset_id", "batch_id", "timestamp",
)

def find_column(df: pd.DataFrame, candidates: Iterable[str], purpose: str) -> str:
    for col in candidates:
        if col in df.columns:
            return col
    raise ValueError(
        f"Could not find {purpose} column. Tried {list(candidates)}. "
        f"Available columns: {list(df.columns)}"
    )

def resolve_features(df: pd.DataFrame) -> list[str]:
    features = []
    for canonical, aliases in FEATURE_ALIASES.items():
        found = next((name for name in aliases if name in df.columns), None)
        if found:
            features.append(found)
    if len(features) < 4:
        raise ValueError(
            "Expected at least 4 telemetry features. Found "
            f"{features}. Available columns: {list(df.columns)}"
        )
    # Safety guard: no labels, identifiers, or fault-injection metadata.
    for feature in features:
        if any(token in feature.lower() for token in FORBIDDEN_FEATURE_TOKENS):
            raise ValueError(f"Unsafe feature selected: {feature}")
    return features

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", default="outputs/day8_episode_split_dataset.csv",
        help="Day 8 dataset containing episode-level train/validation/test split",
    )
    parser.add_argument("--output-dir", default="outputs/day9")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--trees", type=int, default=300)
    args = parser.parse_args()

    source = Path(args.input)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        raise FileNotFoundError(
            f"Input not found: {source}. Run the Day 8 dataset generator first "
            "or pass --input with the correct CSV path."
        )

    df = pd.read_csv(source)
    target_col = find_column(df, TARGET_CANDIDATES, "point anomaly target")
    split_col = find_column(df, SPLIT_CANDIDATES, "data split")
    episode_col = find_column(df, EPISODE_CANDIDATES, "episode identifier")
    scenario_col = next((c for c in SCENARIO_CANDIDATES if c in df.columns), None)
    features = resolve_features(df)

    # Normalise split labels without changing the source file.
    split_values = df[split_col].astype(str).str.lower().str.strip()
    train_mask = split_values.isin(["train", "training"])
    test_mask = split_values.isin(["test", "testing"])
    if not train_mask.any() or not test_mask.any():
        raise ValueError(
            f"Need train and test rows in '{split_col}'. "
            f"Found: {sorted(split_values.unique().tolist())}"
        )

    train = df.loc[train_mask].copy()
    test = df.loc[test_mask].copy()
    train_episodes = set(train[episode_col].astype(str))
    test_episodes = set(test[episode_col].astype(str))
    overlap = train_episodes & test_episodes
    if overlap:
        raise ValueError(
            "Episode leakage detected: train/test share episode IDs: "
            f"{sorted(overlap)[:10]}"
        )

    X_train = train[features].apply(pd.to_numeric, errors="coerce")
    X_test = test[features].apply(pd.to_numeric, errors="coerce")
    y_train = pd.to_numeric(train[target_col], errors="raise").astype(int)
    y_test = pd.to_numeric(test[target_col], errors="raise").astype(int)
    if y_train.nunique() < 2:
        raise ValueError("Training target contains only one class.")

    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=args.trees,
            class_weight="balanced",
            random_state=args.seed,
            n_jobs=-1,
            min_samples_leaf=2,
        )),
    ])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    report = classification_report(
        y_test, predictions, labels=[0, 1],
        target_names=["normal", "anomaly"], output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_test, predictions, labels=[0, 1])
    summary = {
        "model": "RandomForestClassifier",
        "target": target_col,
        "features": features,
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "train_episodes": int(len(train_episodes)),
        "test_episodes": int(len(test_episodes)),
        "episode_overlap": int(len(overlap)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision_macro": float(precision_score(y_test, predictions, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, predictions, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, predictions, average="macro", zero_division=0)),
        "confusion_matrix_labels": ["normal", "anomaly"],
        "confusion_matrix": cm.tolist(),
        "classification_report": report,
    }
    (out / "day9_metrics.json").write_text(json.dumps(summary, indent=2))
    pd.DataFrame(report).T.to_csv(out / "day9_classification_report.csv")
    pd.DataFrame(
        cm, index=["actual_normal", "actual_anomaly"],
        columns=["predicted_normal", "predicted_anomaly"],
    ).to_csv(out / "day9_confusion_matrix.csv")

    prediction_frame = test.copy()
    prediction_frame["actual_label"] = y_test.to_numpy()
    prediction_frame["predicted_label"] = predictions
    prediction_frame["anomaly_probability"] = probabilities
    prediction_frame["error_type"] = np.select(
        [
            (prediction_frame["actual_label"] == 0) & (prediction_frame["predicted_label"] == 1),
            (prediction_frame["actual_label"] == 1) & (prediction_frame["predicted_label"] == 0),
        ],
        ["false_positive", "false_negative"],
        default="correct",
    )
    prediction_frame.to_csv(out / "day9_test_predictions_with_errors.csv", index=False)
    prediction_frame[prediction_frame["error_type"] != "correct"].to_csv(
        out / "day9_misclassified_readings.csv", index=False
    )

    # Native impurity importance and held-out permutation importance.
    classifier = model.named_steps["classifier"]
    native = pd.DataFrame({
        "feature": features,
        "importance": classifier.feature_importances_,
    }).sort_values("importance", ascending=False)
    native.to_csv(out / "day9_feature_importance.csv", index=False)

    perm = permutation_importance(
        model, X_test, y_test, n_repeats=10,
        random_state=args.seed, scoring="f1_macro", n_jobs=-1,
    )
    permutation = pd.DataFrame({
        "feature": features,
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False)
    permutation.to_csv(out / "day9_permutation_importance.csv", index=False)

    # Breakdown by scenario and independent episode.
    group_cols = [scenario_col] if scenario_col else []
    group_cols.append(episode_col)
    episode_rows = []
    for keys, group in prediction_frame.groupby(group_cols, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(group_cols, keys))
        row.update({
            "readings": int(len(group)),
            "accuracy": float(accuracy_score(group["actual_label"], group["predicted_label"])),
            "f1": float(f1_score(group["actual_label"], group["predicted_label"], zero_division=0)),
            "false_positives": int((group["error_type"] == "false_positive").sum()),
            "false_negatives": int((group["error_type"] == "false_negative").sum()),
        })
        episode_rows.append(row)
    pd.DataFrame(episode_rows).to_csv(out / "day9_episode_metrics.csv", index=False)

    if scenario_col:
        scenario_rows = []
        for scenario, group in prediction_frame.groupby(scenario_col, dropna=False):
            scenario_rows.append({
                "scenario": scenario,
                "readings": int(len(group)),
                "accuracy": float(accuracy_score(group["actual_label"], group["predicted_label"])),
                "f1_macro": float(f1_score(group["actual_label"], group["predicted_label"], average="macro", zero_division=0)),
                "false_positives": int((group["error_type"] == "false_positive").sum()),
                "false_negatives": int((group["error_type"] == "false_negative").sum()),
            })
        pd.DataFrame(scenario_rows).to_csv(out / "day9_scenario_metrics.csv", index=False)

    print("Day 9 evaluation complete.")
    print(f"Input: {source}")
    print(f"Train: {len(train)} rows / {len(train_episodes)} episodes")
    print(f"Test:  {len(test)} rows / {len(test_episodes)} episodes")
    print(f"Accuracy: {summary['accuracy']:.4f}")
    print(f"Macro F1:  {summary['f1_macro']:.4f}")
    print(f"False positives: {(prediction_frame['error_type'] == 'false_positive').sum()}")
    print(f"False negatives: {(prediction_frame['error_type'] == 'false_negative').sum()}")
    print(f"Outputs: {out.resolve()}")

if __name__ == "__main__":
    main()
