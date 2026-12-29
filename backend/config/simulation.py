from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationConfig:
    step_minutes: int = 5
    ambient_temperature_c: float = 32.0
    simulation_minutes: int = 180
    random_seed: int = 42
    ambient_daily_mean_c: float = 31.0
    ambient_daily_amplitude_c: float = 4.0
    ambient_noise_std_c: float = 0.25
    door_open_duration_minutes: int = 2
    door_open_heat_rate_c_per_min: float = 0.18


# Illustrative simulation profiles only. Use authorised product specifications
# for any real deployment or research claim.
PRODUCT_PROFILES = {
    "VACCINE_SIM": {"min_c": 2.0, "max_c": 8.0},
    "BIOLOGIC_SIM": {"min_c": 2.0, "max_c": 8.0},
    "FROZEN_SIM": {"min_c": -25.0, "max_c": -15.0},
    "INSULIN_SIM": {"min_c": 2.0, "max_c": 8.0},
}
