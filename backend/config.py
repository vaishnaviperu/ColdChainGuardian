from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationConfig:
    step_minutes: int = 5
    ambient_temperature_c: float = 32.0
    simulation_minutes: int = 180
    random_seed: int = 42


# Illustrative profiles only. Replace with product-specific, authorised
# handling specifications before using any real-world data or decisions.
PRODUCT_PROFILES = {
    "VACCINE_SIM": {"min_c": 2.0, "max_c": 8.0},
    "BIOLOGIC_SIM": {"min_c": 2.0, "max_c": 8.0},
    "FROZEN_SIM": {"min_c": -25.0, "max_c": -15.0},
    "INSULIN_SIM": {"min_c": 2.0, "max_c": 8.0},
}
