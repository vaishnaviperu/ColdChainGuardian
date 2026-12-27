from backend.config import PRODUCT_PROFILES


class CargoManager:
    def __init__(self, network, logger) -> None:
        self.network = network
        self.logger = logger

    def _is_temperature_compatible(self, batch, truck) -> bool:
        profile = PRODUCT_PROFILES.get(batch.product_type)
        if profile is None:
            return False
        if truck.temperature_band == "CHILLED":
            return profile["min_c"] >= 2.0 and profile["max_c"] <= 8.0
        if truck.temperature_band == "FROZEN":
            return profile["min_c"] >= -25.0 and profile["max_c"] <= -15.0
        return False

    def load_eligible_batches(self, truck, time_min: float = 0.0) -> list[str]:
        warehouse = self.network.warehouses.get(truck.location)
        if warehouse is None:
            raise ValueError(f"{truck.truck_id} is not located at a warehouse")

        loaded_ids = []
        for batch in warehouse.batches:
            if batch.status != "STORED":
                continue
            if batch.destination_id not in truck.route:
                continue
            if batch.quantity > truck.remaining_capacity:
                self.logger.event(
                    time_min, truck.truck_id, "LOAD_REJECTED_CAPACITY",
                    f"{batch.batch_id}: needs {batch.quantity}, "
                    f"remaining capacity {truck.remaining_capacity}",
                )
                continue
            if not self._is_temperature_compatible(batch, truck):
                self.logger.event(
                    time_min, truck.truck_id, "LOAD_REJECTED_TEMPERATURE",
                    f"{batch.batch_id}: incompatible with {truck.temperature_band} truck",
                )
                continue

            batch.status = "LOADED"
            batch.assigned_truck_id = truck.truck_id
            truck.cargo.append(batch)
            loaded_ids.append(batch.batch_id)
            self.logger.event(
                time_min, truck.truck_id, "BATCH_LOADED",
                f"{batch.batch_id}: {batch.quantity} units for {batch.destination_id}",
            )

        return loaded_ids

    def deliver_for_location(self, truck, destination_id: str, time_min: float) -> list[str]:
        delivered_ids = []
        for batch in truck.cargo:
            if batch.status == "LOADED" and batch.destination_id == destination_id:
                batch.status = "DELIVERED"
                delivered_ids.append(batch.batch_id)
                deadline = batch.delivery_deadline_minute
                if deadline is not None:
                    result = "ON_TIME" if time_min <= deadline else "LATE"
                    self.logger.event(
                        time_min, batch.batch_id, f"DELIVERY_{result}",
                        f"Delivered at minute {time_min:.0f}; deadline minute {deadline}",
                    )
                self.logger.event(
                    time_min, truck.truck_id, "BATCH_DELIVERED",
                    f"{batch.batch_id}: {batch.quantity} units delivered to {destination_id}",
                )
        return delivered_ids
