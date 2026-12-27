"""In-memory service exposing the recorded Day 21 SimPy telemetry."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.config import PRODUCT_PROFILES
from backend.simulation.environment import ColdChainSimulation


class SimulationService:
    """Owns one deterministic simulation run for the lifetime of the API process."""

    def __init__(self, output_dir: str | Path = "outputs", seed: int = 42) -> None:
        self.output_dir = Path(output_dir)
        self.simulation = ColdChainSimulation(seed=seed, output_dir=self.output_dir)

    @property
    def started(self) -> bool:
        return self.simulation._started

    @property
    def completed(self) -> bool:
        return self.simulation._completed

    def start(self) -> dict[str, Any]:
        self.simulation.start(until_minute=self.simulation.config.simulation_minutes)
        return self.status()

    def status(self) -> dict[str, Any]:
        sim = self.simulation
        return {
            "started": sim._started,
            "completed": sim._completed,
            "simulated_time_min": round(float(sim.env.now), 2),
            "configured_duration_min": sim.config.simulation_minutes,
            "truck_readings": len(sim.logger.sensor_readings),
            "warehouse_readings": len(sim.logger.warehouse_readings),
            "batch_exposure_readings": len(sim.logger.batch_exposure_readings),
            "events": len(sim.logger.events),
            "data_source": "SimPy software simulation",
        }

    def fleet(self) -> list[dict[str, Any]]:
        sim = self.simulation
        latest: dict[str, dict[str, Any]] = {}
        for row in sim.logger.sensor_readings:
            latest[row["truck_id"]] = row
        result = []
        for truck_id, truck in sim.network.trucks.items():
            reading = latest.get(truck_id, {})
            result.append({
                "truck_id": truck.truck_id,
                "name": truck.name,
                "location": truck.location,
                "route": list(truck.route),
                "temperature_c": reading.get("temperature_c", truck.temperature_c),
                "ambient_temperature_c": reading.get("ambient_temperature_c"),
                "cooling_on": truck.cooling_on,
                "door_open": truck.door_open,
                "refrigeration_status": truck.refrigeration_status,
                "active_fault": truck.active_fault,
                "load_units": truck.load_units,
                "capacity_units": truck.capacity_units,
                "remaining_capacity": truck.remaining_capacity,
                "status": "COMPLETED" if sim._completed else ("RUNNING" if sim._started else "NOT_STARTED"),
            })
        return result

    def warehouses(self) -> list[dict[str, Any]]:
        sim = self.simulation
        latest: dict[str, dict[str, Any]] = {}
        for row in sim.logger.warehouse_readings:
            latest[row["warehouse_id"]] = row
        result = []
        for warehouse_id, warehouse in sim.network.warehouses.items():
            reading = latest.get(warehouse_id, {})
            result.append({
                "warehouse_id": warehouse.warehouse_id,
                "name": warehouse.name,
                "location": warehouse.location,
                "temperature_c": reading.get("temperature_c", warehouse.temperature_c),
                "ambient_temperature_c": reading.get("ambient_temperature_c"),
                "refrigeration_on": warehouse.refrigeration_on,
                "active_fault": warehouse.active_fault,
                "capacity_units": warehouse.capacity_units,
                "used_capacity": warehouse.used_capacity,
                "available_capacity": warehouse.available_capacity,
                "status": "COMPLETED" if sim._completed else ("RUNNING" if sim._started else "NOT_STARTED"),
            })
        return result

    def batches(self) -> list[dict[str, Any]]:
        rows = []
        for batch in self.simulation.all_batches.values():
            profile = PRODUCT_PROFILES.get(batch.product_type, {})
            rows.append({
                "batch_id": batch.batch_id,
                "product_type": batch.product_type,
                "quantity": batch.quantity,
                "warehouse_id": batch.warehouse_id,
                "destination_id": batch.destination_id,
                "assigned_truck_id": batch.assigned_truck_id,
                "status": batch.status,
                "temperature_status": batch.temperature_status,
                "min_allowed_temp_c": profile.get("min_c"),
                "max_allowed_temp_c": profile.get("max_c"),
                "cumulative_exposure_c_min": round(batch.cumulative_exposure_c_min, 4),
                "excursion_minutes": round(batch.excursion_minutes, 2),
                "min_observed_temp_c": batch.min_observed_temp_c,
                "max_observed_temp_c": batch.max_observed_temp_c,
                "delivery_deadline_minute": batch.delivery_deadline_minute,
            })
        return rows

    def truck_telemetry(self, truck_id: str | None = None, limit: int = 1000) -> list[dict[str, Any]]:
        rows = self.simulation.logger.sensor_readings
        if truck_id:
            rows = [row for row in rows if row["truck_id"] == truck_id]
        return rows[-max(1, min(limit, 5000)):]

    def warehouse_telemetry(self, warehouse_id: str | None = None, limit: int = 1000) -> list[dict[str, Any]]:
        rows = self.simulation.logger.warehouse_readings
        if warehouse_id:
            rows = [row for row in rows if row["warehouse_id"] == warehouse_id]
        return rows[-max(1, min(limit, 5000)):]

    def incidents(self, limit: int = 200) -> list[dict[str, Any]]:
        keywords = ("FAILURE", "EXCEEDED", "EXCURSION", "RISING", "FAULT", "DOOR_OPEN")
        rows = [
            event for event in self.simulation.logger.events
            if any(word in event["event_type"] for word in keywords)
        ]
        return rows[-max(1, min(limit, 1000)):]
