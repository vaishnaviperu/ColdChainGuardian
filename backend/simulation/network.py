
from backend.config.bengaluru_network import BENGALURU_NETWORK
from backend.models.entities import (
    DeliveryLocation,
    InventoryBatch,
    Truck,
    Warehouse,
)


class LogisticsNetwork:
    def __init__(self) -> None:
        # Build warehouses from the Bengaluru network configuration.
        self.warehouses = {
            item["id"]: Warehouse(
                item["id"],
                item["name"],
                item["area"],
                item["capacity"],
            )
            for item in BENGALURU_NETWORK["warehouses"]
        }

        # Build delivery locations from the same configuration.
        self.delivery_locations = {
            item["id"]: DeliveryLocation(
                item["id"],
                item["name"],
                item["area"],
            )
            for item in BENGALURU_NETWORK["delivery_locations"]
        }

        # Existing truck capacities and assignments are preserved.
        self.trucks = {
            "TR-01": Truck(
                "TR-01", "Reefer 01", 120,
                "WH-01", ["DL-01", "DL-02"]
            ),
            "TR-02": Truck(
                "TR-02", "Reefer 02", 100,
                "WH-01", ["DL-03", "DL-04"]
            ),
            "TR-03": Truck(
                "TR-03", "Reefer 03", 110,
                "WH-02", ["DL-05"]
            ),
        }

        self._seed_inventory()

    def _seed_inventory(self) -> None:
        # Illustrative simulated deadlines, not real delivery commitments.
        batch_specs = [
            ("B-001", "VACCINE_SIM", 40, "WH-01", "DL-01", 90),
            ("B-002", "BIOLOGIC_SIM", 30, "WH-01", "DL-02", 120),
            ("B-003", "INSULIN_SIM", 25, "WH-01", "DL-03", 100),
            ("B-004", "VACCINE_SIM", 35, "WH-01", "DL-04", 150),
            ("B-005", "VACCINE_SIM", 20, "WH-02", "DL-05", 120),
            ("B-006", "BIOLOGIC_SIM", 15, "WH-02", "DL-05", 120),
        ]

        for (
            batch_id,
            product,
            qty,
            warehouse_id,
            destination_id,
            deadline,
        ) in batch_specs:
            batch = InventoryBatch(
                batch_id=batch_id,
                product_type=product,
                quantity=qty,
                warehouse_id=warehouse_id,
                destination_id=destination_id,
                delivery_deadline_minute=deadline,
            )

            self.warehouses[warehouse_id].batches.append(batch)

