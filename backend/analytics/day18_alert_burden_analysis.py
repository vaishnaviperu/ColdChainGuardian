from pathlib import Path

import pandas as pd


BASE = Path("outputs/day17_event_threshold_analysis")
OUTPUT = Path("outputs/day18_alert_burden_analysis")
OUTPUT.mkdir(parents=True, exist_ok=True)

COHORT_FILE = Path(
    "data/processed/day2_early_warning_cohort.csv"
)

STRATEGIES = [
    "original_fixed_0.50",
    "original_pooled_0.39",
    "original_nested_threshold",
    "platt_nested_threshold",
]


def read_csv_checked(path):

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def main():

    cohort = pd.read_csv(COHORT_FILE)

    shipment_counts = (
        cohort.groupby("shipment_id")
        .size()
        .to_dict()
    )

    total_observations = len(cohort)

    summary_rows = []
    shipment_rows = []
    efficiency_rows = []

    for strategy in STRATEGIES:

        print("\n" + "=" * 75)
        print("ANALYSING:", strategy)
        print("=" * 75)

        episode_file = BASE / f"{strategy}_episodes.csv"
        false_file = BASE / f"{strategy}_false_alerts.csv"
        redundant_file = BASE / f"{strategy}_redundant_alerts.csv"

        episodes = read_csv_checked(episode_file)
        false_alerts = read_csv_checked(false_file)
        redundant_alerts = read_csv_checked(redundant_file)

        required = [
            "episode_id",
            "shipment_id",
            "alert_start",
            "alert_end",
            "alert_observations",
        ]

        if not episodes.empty:

            missing = [
                column for column in required
                if column not in episodes.columns
            ]

            if missing:
                raise ValueError(
                    f"{episode_file} missing columns: {missing}"
                )

            episodes["alert_start"] = pd.to_datetime(
                episodes["alert_start"], errors="raise"
            )

            episodes["alert_end"] = pd.to_datetime(
                episodes["alert_end"], errors="raise"
            )

            episodes["duration_minutes"] = (
                episodes["alert_end"] -
                episodes["alert_start"]
            ).dt.total_seconds() / 60

            if (episodes["duration_minutes"] < 0).any():
                raise ValueError("Negative episode duration found.")

        false_count = len(false_alerts)
        redundant_count = len(redundant_alerts)
        total_episodes = len(episodes)

        matched_count = (
            total_episodes - false_count - redundant_count
        )

        if matched_count < 0:
            raise ValueError(
                f"Episode classification exceeds total episodes "
                f"for {strategy}."
            )

        total_alert_observations = (
            int(episodes["alert_observations"].sum())
            if total_episodes else 0
        )

        mean_duration = (
            episodes["duration_minutes"].mean()
            if total_episodes else 0
        )

        median_duration = (
            episodes["duration_minutes"].median()
            if total_episodes else 0
        )

        mean_observations = (
            episodes["alert_observations"].mean()
            if total_episodes else 0
        )

        false_per_100 = (
            false_count / total_observations * 100
        )

        matched_percentage = (
            matched_count / total_episodes * 100
            if total_episodes else 0
        )

        false_percentage = (
            false_count / total_episodes * 100
            if total_episodes else 0
        )

        redundant_percentage = (
            redundant_count / total_episodes * 100
            if total_episodes else 0
        )

        summary_rows.append({
            "strategy": strategy,
            "total_observations": total_observations,
            "total_alert_episodes": total_episodes,
            "matched_episodes": matched_count,
            "false_alert_episodes": false_count,
            "redundant_alert_episodes": redundant_count,
            "false_alerts_per_100_observations": false_per_100,
            "matched_episode_percentage": matched_percentage,
            "false_episode_percentage": false_percentage,
            "redundant_episode_percentage": redundant_percentage,
            "total_alert_observations": total_alert_observations,
            "mean_episode_duration_minutes": mean_duration,
            "median_episode_duration_minutes": median_duration,
            "mean_observations_per_episode": mean_observations,
        })

        # Shipment-wise analysis
        for shipment, observation_count in shipment_counts.items():

            shipment_episodes = (
                episodes[
                    episodes["shipment_id"] == shipment
                ]
                if total_episodes else pd.DataFrame()
            )

            shipment_false = (
                false_alerts[
                    false_alerts["shipment_id"] == shipment
                ]
                if not false_alerts.empty else pd.DataFrame()
            )

            shipment_redundant = (
                redundant_alerts[
                    redundant_alerts["shipment_id"] == shipment
                ]
                if not redundant_alerts.empty else pd.DataFrame()
            )

            episode_count = len(shipment_episodes)
            false_count_shipment = len(shipment_false)
            redundant_count_shipment = len(shipment_redundant)

            matched_shipment = (
                episode_count
                - false_count_shipment
                - redundant_count_shipment
            )

            shipment_rows.append({
                "strategy": strategy,
                "shipment_id": shipment,
                "observations": observation_count,
                "alert_episodes": episode_count,
                "matched_episodes": matched_shipment,
                "false_alert_episodes": false_count_shipment,
                "redundant_alert_episodes": redundant_count_shipment,
                "false_alerts_per_100_observations": (
                    false_count_shipment /
                    observation_count * 100
                ),
                "mean_episode_duration_minutes": (
                    shipment_episodes["duration_minutes"].mean()
                    if episode_count else 0
                ),
                "mean_observations_per_episode": (
                    shipment_episodes["alert_observations"].mean()
                    if episode_count else 0
                ),
            })

        efficiency_rows.append({
            "strategy": strategy,
            "total_alert_episodes": total_episodes,
            "matched_episodes": matched_count,
            "false_alert_episodes": false_count,
            "redundant_alert_episodes": redundant_count,
            "alert_episode_precision_percentage": matched_percentage,
            "false_alert_burden_per_100_observations": false_per_100,
        })

        print("Total episodes:", total_episodes)
        print("Matched episodes:", matched_count)
        print("False episodes:", false_count)
        print("Redundant episodes:", redundant_count)
        print("False alerts per 100 observations:", round(false_per_100, 3))
        print("Mean episode duration:", round(mean_duration, 2))
        print("Mean observations per episode:", round(mean_observations, 2))

    summary_df = pd.DataFrame(summary_rows)
    shipment_df = pd.DataFrame(shipment_rows)
    efficiency_df = pd.DataFrame(efficiency_rows)

    summary_df.to_csv(
        OUTPUT / "day18_alert_burden_summary.csv",
        index=False,
    )

    shipment_df.to_csv(
        OUTPUT / "day18_shipment_alert_burden.csv",
        index=False,
    )

    efficiency_df.to_csv(
        OUTPUT / "day18_alert_efficiency_comparison.csv",
        index=False,
    )

    print("\n" + "=" * 90)
    print("DAY 18: OVERALL ALERT BURDEN COMPARISON")
    print("=" * 90)

    print(
        summary_df.round(3).to_string(index=False)
    )

    print("\n" + "=" * 90)
    print("DAY 18: SHIPMENT-WISE ALERT BURDEN")
    print("=" * 90)

    print(
        shipment_df.round(3).to_string(index=False)
    )

    print("\nResults saved to:", OUTPUT)


if __name__ == "__main__":
    main()
