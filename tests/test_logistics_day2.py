from backend.models.entities import InventoryBatch, Truck, Warehouse
from backend.optimization.route_planner import RoutePlanner
from backend.simulation.cargo_manager import CargoManager
from backend.simulation.logger import EventLogger
from backend.simulation.network import LogisticsNetwork


def test_route_planner_returns_connected_shortest_route():
    planner = RoutePlanner()
    result = planner.plan("WH-01", "DL-02")
    assert result.nodes[0] == "WH-01"
    assert result.nodes[-1] == "DL-02"
    assert result.distance_km > 0
    assert result.travel_minutes > 0


def test_initial_fleet_loads_only_batches_for_its_route_and_within_capacity():
    network = LogisticsNetwork()
    logger = EventLogger()
    manager = CargoManager(network, logger)

    for truck in network.trucks.values():
        manager.load_eligible_batches(truck)

    for truck in network.trucks.values():
        assert truck.load_units <= truck.capacity_units
        assert all(batch.destination_id in truck.route for batch in truck.cargo)
        assert all(batch.status == "LOADED" for batch in truck.cargo)


def test_frozen_batch_is_rejected_by_chilled_truck():
    network = LogisticsNetwork()
    logger = EventLogger()
    manager = CargoManager(network, logger)
    truck = network.trucks["TR-03"]

    frozen = InventoryBatch(
        "B-FROZEN-TEST", "FROZEN_SIM", 10, "WH-02", "DL-05"
    )
    network.warehouses["WH-02"].batches.append(frozen)

    manager.load_eligible_batches(truck)

    assert frozen.status == "STORED"
    assert frozen not in truck.cargo
    assert any(e["event_type"] == "LOAD_REJECTED_TEMPERATURE" for e in logger.events)


def test_warehouse_capacity_accounting():
    warehouse = Warehouse("WH-X", "Test", "Test location", 100)
    warehouse.batches.append(
        InventoryBatch("B-X", "VACCINE_SIM", 30, "WH-X", "DL-01")
    )
    assert warehouse.used_capacity == 30
    assert warehouse.available_capacity == 70
