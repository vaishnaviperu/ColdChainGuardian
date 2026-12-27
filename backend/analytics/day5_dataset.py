"""Generate labelled synthetic cold-chain telemetry for Day 5.

Educational simulation data only. These labels describe simulated operating
conditions; they are not pharmaceutical stability or product-quality labels.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


SCENARIOS = (
    "normal",
    "gradual_excursion",
    "sudden_excursion",
    "sensor_anomaly",
    "refrigeration_failure",
    "door_open",
)


def _scenario_temperature(
    rng: np.random.Generator,
    scenario: str,
    n: int,
    base_temp: float,
    ambient: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return temperature, cooling state, and door state arrays."""
    noise = rng.normal(0.0, 0.12, n)
    t = np.full(n, base_temp, dtype=float) + noise
    cooling = np.ones(n, dtype=int)
    door = np.zeros(n, dtype=int)

    if scenario == "normal":
        t += rng.normal(0.0, 0.18, n)
    elif scenario == "gradual_excursion":
        start = n // 4
        ramp = np.linspace(0.0, 5.0, n - start)
        t[start:] += ramp
        cooling[max(start, 1):] = 0
    elif scenario == "sudden_excursion":
        start = n // 2
        t[start:] += 4.5
        cooling[start:] = 0
    elif scenario == "sensor_anomaly":
        # The physical process remains mostly stable; the sensor has spikes.
        spike_count = max(2, n // 18)
        indices = rng.choice(n, size=spike_count, replace=False)
        t[indices] += rng.choice([-1.0, 1.0], size=spike_count) * rng.uniform(
            4.0, 7.0, size=spike_count
        )
    elif scenario == "refrigeration_failure":
        start = n // 3
        cooling[start:] = 0
        t[start:] += np.linspace(0.0, 6.0, n - start)
    elif scenario == "door_open":
        start = n // 2
        end = min(n, start + max(3, n // 8))
        door[start:end] = 1
        t[start:end] += np.linspace(0.8, 2.5, end - start)
        t[end:] += max(0, end - start) * 0.04

    # Ambient influence is a contextual feature, not a medical threshold.
    t += (ambient - 25.0) * 0.015
    return t, cooling, door


def generate_dataset(
    output_path: str | Path,
    *,
    seed: int = 42,
    samples_per_scenario: int = 240,
    min_temp_c: float = 2.0,
    max_temp_c: float = 8.0,
) -> pd.DataFrame:
    """Create a reproducible, labelled telemetry dataset and save it as CSV."""
    if samples_per_scenario < 40:
        raise ValueError("samples_per_scenario must be at least 40")
    if min_temp_c >= max_temp_c:
        raise ValueError("min_temp_c must be less than max_temp_c")

    rng = np.random.default_rng(seed)
    frames: list[pd.DataFrame] = []
    sample_id = 0

    for scenario in SCENARIOS:
        n = samples_per_scenario
        ambient = rng.uniform(24.0, 38.0)
        base_temp = rng.uniform(3.2, 5.8)
        temperatures, cooling, door = _scenario_temperature(
            rng, scenario, n, base_temp, ambient
        )
        timestamps = np.arange(n, dtype=int) * 5
        rate = np.gradient(temperatures, 5.0)
        outside = (temperatures < min_temp_c) | (temperatures > max_temp_c)

        # Rolling features are computed within each simulated episode.
        temp_series = pd.Series(temperatures)
        rolling_mean = temp_series.rolling(3, min_periods=1).mean().to_numpy()
        rolling_std = temp_series.rolling(3, min_periods=1).std().fillna(0).to_numpy()

        frame = pd.DataFrame({
            "sample_id": np.arange(sample_id, sample_id + n),
            "episode_id": f"EP-{scenario.upper()}",
            "time_min": timestamps,
            "asset_type": rng.choice(["truck", "warehouse"], size=n),
            "asset_id": rng.choice(["TR-01", "TR-02", "TR-03", "WH-01", "WH-02"], size=n),
            "temperature_c": np.round(temperatures, 3),
            "ambient_temperature_c": round(float(ambient), 3),
            "cooling_on": cooling,
            "door_open": door,
            "temperature_rate_c_per_min": np.round(rate, 4),
            "rolling_mean_3": np.round(rolling_mean, 3),
            "rolling_std_3": np.round(rolling_std, 3),
            "outside_illustrative_range": outside.astype(int),
            "scenario_label": scenario,
            "anomaly_label": int(scenario != "normal"),
            "excursion_label": outside.astype(int),
        })
        frames.append(frame)
        sample_id += n

    dataset = pd.concat(frames, ignore_index=True)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(output, index=False)
    return dataset


def build_dataset_from_logs(
    sensor_csv: str | Path,
    output_csv: str | Path,
    *,
    min_temp_c: float = 2.0,
    max_temp_c: float = 8.0,
) -> pd.DataFrame:
    """Label existing truck sensor logs as a supplementary real-run dataset.

    This labels only threshold excursions. It does not infer the root cause.
    """
    data = pd.read_csv(sensor_csv)
    lower_to_original = {c.lower(): c for c in data.columns}

    def find_column(candidates: Iterable[str], required: bool = True):
        for candidate in candidates:
            if candidate in lower_to_original:
                return lower_to_original[candidate]
        if required:
            raise ValueError(
                f"Could not find any of these columns in {sensor_csv}: "
                f"{', '.join(candidates)}. Available: {list(data.columns)}"
            )
        return None

    temp_col = find_column(("temperature_c", "temperature", "temp_c", "temp"))
    time_col = find_column(("time_min", "time", "timestamp"), required=False)
    asset_col = find_column(("truck_id", "asset_id", "vehicle_id"), required=False)
    cooling_col = find_column(("cooling_on", "refrigeration_on"), required=False)
    door_col = find_column(("door_open",), required=False)

    result = pd.DataFrame()
    result["temperature_c"] = pd.to_numeric(data[temp_col], errors="coerce")
    result["time_min"] = (
        pd.to_numeric(data[time_col], errors="coerce")
        if time_col else np.arange(len(data), dtype=int)
    )
    result["asset_id"] = data[asset_col].astype(str) if asset_col else "UNKNOWN"
    result["cooling_on"] = (
        pd.to_numeric(data[cooling_col], errors="coerce").fillna(0).astype(int)
        if cooling_col else 0
    )
    result["door_open"] = (
        pd.to_numeric(data[door_col], errors="coerce").fillna(0).astype(int)
        if door_col else 0
    )
    result = result.dropna(subset=["temperature_c"]).reset_index(drop=True)
    result["excursion_label"] = (
        (result["temperature_c"] < min_temp_c)
        | (result["temperature_c"] > max_temp_c)
    ).astype(int)
    result["source"] = "simulator_log"
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_csv, index=False)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Day 5 cold-chain telemetry dataset")
    parser.add_argument("--output", default="outputs/day5_synthetic_dataset.csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--samples-per-scenario", type=int, default=240)
    parser.add_argument("--min-temp", type=float, default=2.0)
    parser.add_argument("--max-temp", type=float, default=8.0)
    args = parser.parse_args()

    dataset = generate_dataset(
        args.output,
        seed=args.seed,
        samples_per_scenario=args.samples_per_scenario,
        min_temp_c=args.min_temp,
        max_temp_c=args.max_temp,
    )
    print("=== ColdChain Guardian: Day 5 dataset generated ===")
    print(f"Rows: {len(dataset)}")
    print(f"Scenarios: {dataset['scenario_label'].nunique()}")
    print(f"Anomaly rows: {int(dataset['anomaly_label'].sum())}")
    print(f"Excursion rows: {int(dataset['excursion_label'].sum())}")
    print(f"Saved: {args.output}")
    print("\nScenario distribution:")
    print(dataset["scenario_label"].value_counts().to_string())


if __name__ == "__main__":
    main()
