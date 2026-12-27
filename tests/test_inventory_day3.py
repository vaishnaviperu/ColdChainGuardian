import pytest

from backend.simulation.environment import ColdChainSimulation
from backend.simulation.inventory_manager import InventoryManager
from backend.simulation.logger import EventLogger
from backend.simulation.network import LogisticsNetwork


def make_manager():
    network = LogisticsNetwork()
    logger = EventLogger()
    return network, logger, InventoryManager(network, logger)


def test_reserve_and_release_batch():
    network, logger, manager = make_manager()
    assert manager.reserve_batch("B-001", "ORDER-1")
    batch = manager.find_batch("B-001")
    assert batch.status == "RESERVED"
    assert batch.reserved_by == "ORDER-1"
    assert manager.release_reservation("B-001", "ORDER-1")
    assert batch.status == "STORED"
    assert batch.reserved_by is None


def test_replenishment_respects_warehouse_capacity():
    network, logger, manager = make_manager()
    warehouse = network.warehouses["WH-01"]
    before = warehouse.used_capacity
    manager.replenish("WH-01", "B-NEW", "VACCINE_SIM", 10, "DL-01")
    assert warehouse.used_capacity == before + 10
    with pytest.raises(ValueError, match="Insufficient warehouse capacity"):
        manager.replenish(
            "WH-01", "B-TOO-BIG", "VACCINE_SIM",
            warehouse.available_capacity + 1, "DL-01"
        )


def test_transfer_updates_warehouse_ownership():
    network, logger, manager = make_manager()
    batch = manager.find_batch("B-001")
    assert manager.transfer("B-001", "WH-02")
    assert batch.warehouse_id == "WH-02"
    assert batch in network.warehouses["WH-02"].batches
    assert batch not in network.warehouses["WH-01"].batches


def test_reserved_batch_cannot_be_transferred():
    network, logger, manager = make_manager()
    assert manager.reserve_batch("B-001", "PICK-1")
    assert manager.transfer("B-001", "WH-02") is False
    assert manager.find_batch("B-001").warehouse_id == "WH-01"


def test_day3_simulation_records_warehouse_temperatures(tmp_path):
    simulation = ColdChainSimulation(seed=42, output_dir=tmp_path)
    simulation.run(until_minute=30)
    assert len(simulation.logger.warehouse_readings) > 0
    assert {r["warehouse_id"] for r in simulation.logger.warehouse_readings} == {
        "WH-01", "WH-02"
    }
