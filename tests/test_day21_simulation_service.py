from backend.api.simulation_service import SimulationService


def test_simulation_service_starts_once_and_exposes_expected_network(tmp_path):
    service = SimulationService(output_dir=tmp_path)
    before = service.status()
    assert before["started"] is False
    assert before["truck_readings"] == 0

    result = service.start()
    assert result["started"] is True
    assert result["completed"] is True
    assert result["simulated_time_min"] == 180
    assert result["truck_readings"] > 0
    assert result["warehouse_readings"] > 0

    # A second start must not schedule duplicate SimPy processes.
    event_count = result["events"]
    second = service.start()
    assert second["events"] == event_count


def test_fleet_warehouse_batch_and_incident_views(tmp_path):
    service = SimulationService(output_dir=tmp_path)
    service.start()

    assert len(service.fleet()) == 3
    assert len(service.warehouses()) == 2
    assert len(service.batches()) == 6
    assert len(service.truck_telemetry()) > 0
    assert len(service.warehouse_telemetry()) > 0
    assert isinstance(service.incidents(), list)

    assert {item["truck_id"] for item in service.fleet()} == {"TR-01", "TR-02", "TR-03"}
    assert {item["warehouse_id"] for item in service.warehouses()} == {"WH-01", "WH-02"}
