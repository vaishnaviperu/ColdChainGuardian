from backend.simulation.thermal_model import ThermalModel


def test_temperature_rises_when_cooling_is_off():
    model = ThermalModel(ambient_temperature_c=32.0, tau_minutes=90.0)
    next_temp = model.step(5.0, 5, cooling_on=False)
    assert next_temp > 5.0


def test_temperature_is_stable_or_cools_when_cooling_is_on():
    model = ThermalModel(ambient_temperature_c=32.0, tau_minutes=90.0)
    next_temp = model.step(5.0, 5, cooling_on=True)
    assert next_temp < 5.0
