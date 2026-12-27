from backend.models.entities import InventoryBatch


class InventoryManager:
    """Inventory ledger with capacity-safe reservation, replenishment and transfers."""

    def __init__(self, network, logger) -> None:
        self.network = network
        self.logger = logger

    def find_batch(self, batch_id: str) -> InventoryBatch:
        for warehouse in self.network.warehouses.values():
            for batch in warehouse.batches:
                if batch.batch_id == batch_id:
                    return batch
        raise ValueError(f"Unknown batch: {batch_id}")

    def reserve_batch(self, batch_id: str, reservation_id: str, time_min: float = 0) -> bool:
        batch = self.find_batch(batch_id)
        if batch.status != "STORED":
            self.logger.event(time_min, batch_id, "RESERVATION_REJECTED",
                              f"Batch status is {batch.status}, expected STORED")
            return False
        batch.status = "RESERVED"
        batch.reserved_by = reservation_id
        self.logger.event(time_min, batch_id, "BATCH_RESERVED",
                          f"Reserved by {reservation_id}")
        return True

    def release_reservation(self, batch_id: str, reservation_id: str, time_min: float = 0) -> bool:
        batch = self.find_batch(batch_id)
        if batch.status != "RESERVED" or batch.reserved_by != reservation_id:
            return False
        batch.status = "STORED"
        batch.reserved_by = None
        self.logger.event(time_min, batch_id, "RESERVATION_RELEASED",
                          f"Released reservation {reservation_id}")
        return True

    def replenish(
        self, warehouse_id: str, batch_id: str, product_type: str,
        quantity: int, destination_id: str, time_min: float = 0,
        delivery_deadline_minute: int | None = None,
    ) -> InventoryBatch:
        if warehouse_id not in self.network.warehouses:
            raise ValueError(f"Unknown warehouse: {warehouse_id}")
        if quantity <= 0:
            raise ValueError("Replenishment quantity must be positive")
        if destination_id not in self.network.delivery_locations:
            raise ValueError(f"Unknown delivery location: {destination_id}")
        if any(batch.batch_id == batch_id for wh in self.network.warehouses.values()
               for batch in wh.batches):
            raise ValueError(f"Duplicate batch ID: {batch_id}")

        warehouse = self.network.warehouses[warehouse_id]
        if quantity > warehouse.available_capacity:
            self.logger.event(time_min, warehouse_id, "REPLENISHMENT_REJECTED",
                              f"{batch_id}: needs {quantity}, available {warehouse.available_capacity}")
            raise ValueError("Insufficient warehouse capacity")

        batch = InventoryBatch(
            batch_id=batch_id,
            product_type=product_type,
            quantity=quantity,
            warehouse_id=warehouse_id,
            destination_id=destination_id,
            delivery_deadline_minute=delivery_deadline_minute,
        )
        warehouse.batches.append(batch)
        self.logger.event(time_min, warehouse_id, "INVENTORY_REPLENISHED",
                          f"{batch_id}: added {quantity} units")
        return batch

    def transfer(
        self, batch_id: str, destination_warehouse_id: str, time_min: float = 0
    ) -> bool:
        batch = self.find_batch(batch_id)
        if destination_warehouse_id not in self.network.warehouses:
            raise ValueError(f"Unknown destination warehouse: {destination_warehouse_id}")
        if batch.status != "STORED":
            self.logger.event(time_min, batch_id, "TRANSFER_REJECTED",
                              f"Cannot transfer batch with status {batch.status}")
            return False

        source = self.network.warehouses[batch.warehouse_id]
        destination = self.network.warehouses[destination_warehouse_id]
        if source.warehouse_id == destination.warehouse_id:
            return True
        if batch.quantity > destination.available_capacity:
            self.logger.event(time_min, batch_id, "TRANSFER_REJECTED_CAPACITY",
                              f"{destination_warehouse_id} has only "
                              f"{destination.available_capacity} units available")
            return False

        source.batches.remove(batch)
        old_warehouse = batch.warehouse_id
        batch.warehouse_id = destination_warehouse_id
        destination.batches.append(batch)
        self.logger.event(time_min, batch_id, "INVENTORY_TRANSFERRED",
                          f"{old_warehouse} -> {destination_warehouse_id}")
        return True

    def inventory_snapshot(self) -> list[dict]:
        rows = []
        for warehouse in self.network.warehouses.values():
            for batch in warehouse.batches:
                rows.append({
                    "warehouse_id": warehouse.warehouse_id,
                    "batch_id": batch.batch_id,
                    "product_type": batch.product_type,
                    "quantity": batch.quantity,
                    "destination_id": batch.destination_id,
                    "status": batch.status,
                    "reserved_by": batch.reserved_by,
                    "assigned_truck_id": batch.assigned_truck_id,
                    "delivery_deadline_minute": batch.delivery_deadline_minute,
                })
        return rows
