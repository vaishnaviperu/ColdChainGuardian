from dataclasses import dataclass


@dataclass
class ThermalModel:
    """Simplified first-order thermal response for synthetic simulation."""

    ambient_temperature_c: float = 32.0
    tau_minutes: float = 90.0
    cooling_rate_c_per_min: float = -0.32
    door_open_heat_rate_c_per_min: float = 0.18

    def step(
        self,
        current_temperature_c: float,
        duration_minutes: float,
        cooling_on: bool,
        ambient_temperature_c: float | None = None,
        door_open: bool = False,
    ) -> float:
        ambient = (
            self.ambient_temperature_c
            if ambient_temperature_c is None
            else ambient_temperature_c
        )
        cooling_effect = self.cooling_rate_c_per_min if cooling_on else 0.0
        door_heat = self.door_open_heat_rate_c_per_min if door_open else 0.0

        rate = (ambient - current_temperature_c) / self.tau_minutes
        rate += cooling_effect + door_heat
        next_temperature = current_temperature_c + duration_minutes * rate
        return round(next_temperature, 3)
