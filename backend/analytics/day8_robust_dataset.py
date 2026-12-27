"""Day 8: generate multi-episode telemetry and leakage-aware episode splits.

All data are synthetic. Targets are explicitly separated:
- scenario_label: which simulated operating scenario generated an episode.
- episode_anomaly_label: whether the episode was generated as non-normal.
- point_anomaly_label: whether this individual sensor observation is a
  configured temperature excursion or an injected sensor spike.
- excursion_label: whether this physical temperature reading is outside the
  configured illustrative bounds.
"""
from __future__ import annotations

import argparse
from pathlib import Path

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


def _make_episode(
    rng: np.random.Generator,
    scenario: str,
    episode_id: str,
    samples: int,
    min_temp_c: float,
    max_temp_c: float,
) -> pd.DataFrame:
    """Build one independent simulated episode with randomized conditions."""
    interval_min = 5
    ambient = float(rng.uniform(22.0, 39.0))
    base_temp = float(rng.uniform(3.0, 6.2))
    temperature = base_temp + rng.normal(0.0, 0.13, samples)
    cooling = np.ones(samples, dtype=int)
    door = np.zeros(samples, dtype=int)
    sensor_spike = np.zeros(samples, dtype=int)

    # Vary fault onset and magnitude between episodes.
    onset = int(rng.integers(max(3, samples // 5), max(4, samples * 4 // 5)))
    duration = int(rng.integers(max(4, samples // 12), max(5, samples // 4)))
    end = min(samples, onset + duration)

    if scenario == "normal":
        temperature += rng.normal(0.0, 0.22, samples)
    elif scenario == "gradual_excursion":
        magnitude = float(rng.uniform(3.0, 7.0))
        temperature[onset:] += np.linspace(0.0, magnitude, samples - onset)
        cooling[onset:] = rng.choice([0, 1], p=[0.85, 0.15])
    elif scenario == "sudden_excursion":
        magnitude = float(rng.uniform(3.0, 7.0))
        temperature[onset:] += magnitude
        cooling[onset:] = rng.choice([0, 1], p=[0.9, 0.1])
    elif scenario == "sensor_anomaly":
        count = int(rng.integers(max(2, samples // 30), max(3, samples // 10)))
        indices = rng.choice(samples, size=count, replace=False)
        temperature[indices] += rng.choice([-1.0, 1.0], size=count) * rng.uniform(
            3.5, 8.0, size=count
        )
        sensor_spike[indices] = 1
    elif scenario == "refrigeration_failure":
        cooling[onset:] = 0
        rise = float(rng.uniform(3.0, 7.0))
        temperature[onset:] += np.linspace(0.0, rise, samples - onset)
    elif scenario == "door_open":
        door[onset:end] = 1
        rise = float(rng.uniform(1.0, 3.5))
        temperature[onset:end] += np.linspace(0.5, rise, end - onset)
        if end < samples:
            temperature[end:] += rise * 0.25

    # Ambient context influences thermal readings modestly.
    temperature += (ambient - 25.0) * 0.012
    time_min = np.arange(samples, dtype=int) * interval_min
    temperature_rate = np.gradient(temperature, float(interval_min))
    rolling = pd.Series(temperature)
    rolling_mean = rolling.rolling(3, min_periods=1).mean().to_numpy()
    rolling_std = rolling.rolling(3, min_periods=1).std().fillna(0).to_numpy()

    excursion = (temperature < min_temp_c) | (temperature > max_temp_c)
    point_anomaly = excursion | (sensor_spike == 1)

    return pd.DataFrame({
        "episode_id": episode_id,
        "time_min": time_min,
        "asset_type": rng.choice(["truck", "warehouse"], size=samples),
        "asset_id": f"{rng.choice(['TR-01', 'TR-02', 'TR-03', 'WH-01', 'WH-02'])}-{episode_id}",
        "temperature_c": np.round(temperature, 3),
        "ambient_temperature_c": round(ambient, 3),
        "cooling_on": cooling,
        "door_open": door,
        "temperature_rate_c_per_min": np.round(temperature_rate, 4),
        "rolling_mean_3": np.round(rolling_mean, 3),
        "rolling_std_3": np.round(rolling_std, 3),
        "sensor_spike_injected": sensor_spike,
        "outside_illustrative_range": excursion.astype(int),
        "scenario_label": scenario,
        "episode_anomaly_label": int(scenario != "normal"),
        "excursion_label": excursion.astype(int),
        "point_anomaly_label": point_anomaly.astype(int),
    })


def generate_robust_dataset(
    output_csv: str | Path,
    *,
    seed: int = 2026,
    episodes_per_scenario: int = 12,
    samples_per_episode: int = 120,
    min_temp_c: float = 2.0,
    max_temp_c: float = 8.0,
) -> pd.DataFrame:
    if episodes_per_scenario < 6:
        raise ValueError("episodes_per_scenario must be at least 6 for grouped splits")
    if samples_per_episode < 40:
        raise ValueError("samples_per_episode must be at least 40")
    if min_temp_c >= max_temp_c:
        raise ValueError("min_temp_c must be less than max_temp_c")

    rng = np.random.default_rng(seed)
    frames = []
    for scenario in SCENARIOS:
        for episode_number in range(episodes_per_scenario):
            episode_id = f"{scenario.upper()}-{episode_number + 1:03d}"
            frames.append(_make_episode(
                rng, scenario, episode_id, samples_per_episode,
                min_temp_c, max_temp_c
            ))

    data = pd.concat(frames, ignore_index=True)
    out = Path(output_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(out, index=False)
    return data


def assign_episode_splits(
    data: pd.DataFrame, *, seed: int = 42,
    train_fraction: float = 0.70, validation_fraction: float = 0.15,
) -> pd.DataFrame:
    required = {"episode_id", "scenario_label"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Dataset missing columns: {sorted(missing)}")
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1:
        raise ValueError("Split fractions must be between 0 and 1")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("Train plus validation fractions must be less than 1")

    result = data.copy()
    result["split"] = ""
    rng = np.random.default_rng(seed)
    groups = result[["episode_id", "scenario_label"]].drop_duplicates()

    for scenario, scenario_groups in groups.groupby("scenario_label"):
        ids = scenario_groups["episode_id"].to_numpy(copy=True)
        rng.shuffle(ids)
        n = len(ids)
        n_train = max(1, int(round(n * train_fraction)))
        n_val = max(1, int(round(n * validation_fraction)))
        if n_train + n_val >= n:
            n_train = n - 2
            n_val = 1
        train_ids = set(ids[:n_train])
        validation_ids = set(ids[n_train:n_train + n_val])
        test_ids = set(ids[n_train + n_val:])
        result.loc[result["episode_id"].isin(train_ids), "split"] = "train"
        result.loc[result["episode_id"].isin(validation_ids), "split"] = "validation"
        result.loc[result["episode_id"].isin(test_ids), "split"] = "test"

    return result


def main():
    parser = argparse.ArgumentParser(description="Generate Day 8 multi-episode telemetry")
    parser.add_argument("--output", default="outputs/day8_robust_dataset.csv")
    parser.add_argument("--episodes-per-scenario", type=int, default=12)
    parser.add_argument("--samples-per-episode", type=int, default=120)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    raw = generate_robust_dataset(
        args.output,
        seed=args.seed,
        episodes_per_scenario=args.episodes_per_scenario,
        samples_per_episode=args.samples_per_episode,
    )
    split = assign_episode_splits(raw, seed=args.seed)
    split_path = Path(args.output).with_name("day8_episode_split_dataset.csv")
    split.to_csv(split_path, index=False)

    print("=== ColdChain Guardian: Day 8 dataset generated ===")
    print(f"Rows: {len(split)}")
    print(f"Independent episodes: {split['episode_id'].nunique()}")
    print(f"Scenarios: {split['scenario_label'].nunique()}")
    print(f"Point anomalies: {int(split['point_anomaly_label'].sum())}")
    print(f"Temperature excursions: {int(split['excursion_label'].sum())}")
    print(f"Raw dataset: {args.output}")
    print(f"Episode-split dataset: {split_path}")
    print("\nEpisodes per split and scenario:")
    print(split[["episode_id", "scenario_label", "split"]]
          .drop_duplicates().groupby(["split", "scenario_label"]).size()
          .unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
