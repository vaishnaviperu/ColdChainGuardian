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
    status: str = "IN_TRANSIT"


@dataclass
class Warehouse:
    warehouse_id: str
    name: str
    location: str
    capacity_units: int
    temperature_c: float = 5.0
    batches: list[InventoryBatch] = field(default_factory=list)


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
