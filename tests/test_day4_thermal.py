from backend.simulation.thermal_model import ThermalModel
from backend.simulation.environment import ColdChainSimulation


def test_temperature_rises_faster_with_door_open():
    model = ThermalModel(ambient_temperature_c=32.0)
    closed = model.step(5.0, 5, cooling_on=True, ambient_temperature_c=32.0)
    opened = model.step(
        5.0, 5, cooling_on=True, ambient_temperature_c=32.0, door_open=True
    )
    assert opened > closed


def test_temperature_rises_when_refrigeration_is_off():
    model = ThermalModel(ambient_temperature_c=32.0)
    result = model.step(5.0, 5, cooling_on=False, ambient_temperature_c=32.0)
    assert result > 5.0


def test_simulation_records_batch_exposure_and_warehouse_sensors(tmp_path):
    simulation = ColdChainSimulation(seed=7, output_dir=tmp_path)
    simulation.run(until_minute=90)
    assert simulation.logger.warehouse_readings
    assert simulation.logger.batch_exposure_readings
    assert {r["warehouse_id"] for r in simulation.logger.warehouse_readings} == {
        "WH-01", "WH-02"
    }


def test_batch_exposure_fields_are_non_negative(tmp_path):
    simulation = ColdChainSimulation(seed=7, output_dir=tmp_path)
    simulation.run(until_minute=90)
    for batch in simulation.inventory_manager.inventory_snapshot():
        assert batch["quantity"] > 0
    for reading in simulation.logger.batch_exposure_readings:
        assert reading["cumulative_exposure_c_min"] >= 0
        assert reading["excursion_minutes"] >= 0
