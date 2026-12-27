from backend.models.entities import (
    DeliveryLocation,
    InventoryBatch,
    Truck,
    Warehouse,
)


class LogisticsNetwork:
    def __init__(self) -> None:
        self.warehouses = {
            "WH-01": Warehouse("WH-01", "Central Cold Store", "Chennai North", 500),
            "WH-02": Warehouse("WH-02", "South Cold Store", "Chennai South", 400),
        }
        self.delivery_locations = {
            "DL-01": DeliveryLocation("DL-01", "City Hospital", "Chennai Central"),
            "DL-02": DeliveryLocation("DL-02", "Coastal Medical Centre", "Chennai East"),
            "DL-03": DeliveryLocation("DL-03", "Research Clinic", "Guindy"),
            "DL-04": DeliveryLocation("DL-04", "Community Health Hub", "Tambaram"),
            "DL-05": DeliveryLocation("DL-05", "Speciality Hospital", "Ambattur"),
        }
        self.trucks = {
            "TR-01": Truck("TR-01", "Reefer 01", 120, "WH-01", ["DL-01", "DL-02"]),
            "TR-02": Truck("TR-02", "Reefer 02", 100, "WH-01", ["DL-03", "DL-04"]),
            "TR-03": Truck("TR-03", "Reefer 03", 110, "WH-02", ["DL-05"]),
        }
        self._seed_inventory()

    def _seed_inventory(self) -> None:
        # All seeded batches are chilled-compatible with the Day 2 fleet.
        # FROZEN_SIM remains defined in config for a future frozen-chain scenario.
        batch_specs = [
            ("B-001", "VACCINE_SIM", 40, "WH-01", "DL-01"),
            ("B-002", "BIOLOGIC_SIM", 30, "WH-01", "DL-02"),
            ("B-003", "INSULIN_SIM", 25, "WH-01", "DL-03"),
            ("B-004", "VACCINE_SIM", 35, "WH-01", "DL-04"),
            ("B-005", "VACCINE_SIM", 20, "WH-02", "DL-05"),
            ("B-006", "BIOLOGIC_SIM", 15, "WH-02", "DL-05"),
        ]
        for batch_id, product, qty, warehouse_id, destination_id in batch_specs:
            batch = InventoryBatch(batch_id, product, qty, warehouse_id, destination_id)
            self.warehouses[warehouse_id].batches.append(batch)
