from dataclasses import dataclass, field
from typing import Optional


@dataclass
class InventoryBatch:
    batch_id: str
    product_type: str
    quantity: int
    warehouse_id: str
    destination_id: str
    priority: int = 1
    status: str = "STORED"
    assigned_truck_id: Optional[str] = None
    reserved_by: Optional[str] = None
    delivery_deadline_minute: Optional[int] = None
    cumulative_exposure_c_min: float = 0.0
    excursion_minutes: float = 0.0
    max_observed_temp_c: Optional[float] = None
    min_observed_temp_c: Optional[float] = None
    temperature_status: str = "NORMAL"


@dataclass
class Warehouse:
    warehouse_id: str
    name: str
    location: str
    capacity_units: int
    temperature_c: float = 5.0
    batches: list[InventoryBatch] = field(default_factory=list)
    refrigeration_on: bool = True
    active_fault: Optional[str] = None

    @property
    def used_capacity(self) -> int:
        return sum(
            batch.quantity for batch in self.batches
            if batch.status in {"STORED", "RESERVED"}
        )

    @property
    def available_capacity(self) -> int:
        return self.capacity_units - self.used_capacity


@dataclass
class DeliveryLocation:
    location_id: str
    name: str
    location: str


@dataclass
class Truck:
    truck_id: str
    name: str
    capacity_units: int
    location: str
    route: list[str]
    temperature_c: float = 5.0
    cooling_on: bool = True
    refrigeration_status: str = "NORMAL"
    current_stop_index: int = 0
    active_fault: Optional[str] = None
    temperature_band: str = "CHILLED"
    cargo: list[InventoryBatch] = field(default_factory=list)
    door_open: bool = False

    @property
    def load_units(self) -> int:
        return sum(batch.quantity for batch in self.cargo if batch.status == "LOADED")

    @property
    def remaining_capacity(self) -> int:
        return self.capacity_units - self.load_units
