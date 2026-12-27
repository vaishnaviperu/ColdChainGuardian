from dataclasses import dataclass


@dataclass
class ThermalModel:
    ambient_temperature_c: float = 32.0
    tau_minutes: float = 90.0
    cooling_rate_c_per_min: float = -0.32

    def step(
        self,
        current_temperature_c: float,
        duration_minutes: float,
        cooling_on: bool,
    ) -> float:
        # Explicit Euler integration of dT/dt = (Tambient - T)/tau + u.
        cooling_effect = self.cooling_rate_c_per_min if cooling_on else 0.0
        rate = (
            (self.ambient_temperature_c - current_temperature_c)
            / self.tau_minutes
            + cooling_effect
        )
        next_temperature = current_temperature_c + duration_minutes * rate
        return round(next_temperature, 3)
