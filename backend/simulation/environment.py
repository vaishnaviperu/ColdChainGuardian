import math
from pathlib import Path

import numpy as np
import simpy

from backend.config import PRODUCT_PROFILES, SimulationConfig
from backend.optimization.route_planner import RoutePlanner
from backend.simulation.cargo_manager import CargoManager
from backend.simulation.fault_injector import FaultInjector
from backend.simulation.inventory_manager import InventoryManager
from backend.simulation.logger import EventLogger
from backend.simulation.network import LogisticsNetwork
from backend.simulation.processes import TruckProcess
from backend.simulation.thermal_model import ThermalModel
from backend.simulation.warehouse_process import WarehouseProcess


class ColdChainSimulation:
    def __init__(self, seed: int = 42, output_dir: Path | None = None) -> None:
        self.config = SimulationConfig(random_seed=seed)
        self.rng = np.random.default_rng(seed)
        self.env = simpy.Environment()
        self.network = LogisticsNetwork()
        # Keep references to every seeded batch, including batches later loaded
        # onto trucks or delivered and removed from their original container.
        self.all_batches = {
            batch.batch_id: batch
            for warehouse in self.network.warehouses.values()
            for batch in warehouse.batches
        }
        self.logger = EventLogger()
        self.route_planner = RoutePlanner()
        self.cargo_manager = CargoManager(self.network, self.logger)
        self.inventory_manager = InventoryManager(self.network, self.logger)

        self.thermal_models = {
            truck_id: ThermalModel(
                ambient_temperature_c=self.config.ambient_temperature_c,
                tau_minutes=90.0,
                cooling_rate_c_per_min=-0.32,
                door_open_heat_rate_c_per_min=self.config.door_open_heat_rate_c_per_min,
            )
            for truck_id in self.network.trucks
        }
        self.warehouse_thermal_models = {
            warehouse_id: ThermalModel(
                ambient_temperature_c=self.config.ambient_temperature_c,
                tau_minutes=180.0,
                cooling_rate_c_per_min=-0.15,
            )
            for warehouse_id in self.network.warehouses
        }
        self.output_dir = output_dir or Path("outputs")
        self._load_initial_cargo()
        self._started = False
        self._completed = False

    @property
    def events(self):
        return self.logger.events

    @property
    def sensor_readings(self):
        return self.logger.sensor_readings

    def ambient_temperature(self, time_min: float) -> float:
        # Synthetic daily cycle with seeded sensor/environment variation.
        phase = (2.0 * math.pi * time_min) / 1440.0
        cycle = self.config.ambient_daily_mean_c + (
            self.config.ambient_daily_amplitude_c * math.sin(phase - math.pi / 2)
        )
        noise = self.rng.normal(0.0, self.config.ambient_noise_std_c)
        return round(float(cycle + noise), 3)

    def _load_initial_cargo(self) -> None:
        for truck in self.network.trucks.values():
            loaded = self.cargo_manager.load_eligible_batches(
                truck, time_min=self.env.now
            )
            self.logger.event(
                self.env.now, truck.truck_id, "CARGO_MANIFEST_CREATED",
                f"Loaded batches: {', '.join(loaded) if loaded else 'none'}; "
                f"load={truck.load_units}/{truck.capacity_units} units",
            )

    def _update_batch_exposure(self, batch, temperature_c: float,
                               duration_minutes: float, source_id: str) -> None:
        profile = PRODUCT_PROFILES.get(batch.product_type)
        if profile is None:
            return

        lower = profile["min_c"]
        upper = profile["max_c"]
        deviation = max(0.0, lower - temperature_c, temperature_c - upper)
        if deviation > 0:
            batch.cumulative_exposure_c_min += deviation * duration_minutes
            batch.excursion_minutes += duration_minutes
            batch.temperature_status = "EXCURSION"
        else:
            batch.temperature_status = "NORMAL"

        batch.max_observed_temp_c = (
            temperature_c if batch.max_observed_temp_c is None
            else max(batch.max_observed_temp_c, temperature_c)
        )
        batch.min_observed_temp_c = (
            temperature_c if batch.min_observed_temp_c is None
            else min(batch.min_observed_temp_c, temperature_c)
        )
        self.logger.batch_exposure(
            self.env.now, batch.batch_id, source_id, temperature_c,
            batch.cumulative_exposure_c_min, batch.excursion_minutes,
            batch.temperature_status,
        )
        if deviation > 0:
            self.logger.event(
                self.env.now, batch.batch_id, "BATCH_TEMPERATURE_EXCURSION",
                f"{source_id}: {temperature_c:.2f}°C outside "
                f"configured [{lower}, {upper}]°C profile",
            )

    def update_truck_temperature(self, truck, duration_minutes: int) -> None:
        ambient = self.ambient_temperature(self.env.now)
        model = self.thermal_models[truck.truck_id]
        previous = truck.temperature_c
        truck.temperature_c = model.step(
            current_temperature_c=truck.temperature_c,
            duration_minutes=duration_minutes,
            cooling_on=truck.cooling_on,
            ambient_temperature_c=ambient,
            door_open=truck.door_open,
        )

        for batch in truck.cargo:
            if batch.status == "LOADED":
                self._update_batch_exposure(
                    batch, truck.temperature_c, duration_minutes, truck.truck_id
                )

        if not truck.cooling_on and truck.temperature_c > previous:
            self.logger.event(
                self.env.now, truck.truck_id, "TEMPERATURE_RISING",
                f"Temperature increased from {previous:.2f}°C "
                f"to {truck.temperature_c:.2f}°C during cooling failure",
            )
        if truck.door_open:
            self.logger.event(
                self.env.now, truck.truck_id, "TRUCK_DOOR_OPEN_HEAT_LOAD",
                f"Door-open thermal effect applied; ambient={ambient:.2f}°C",
            )

    def update_warehouse_temperature(self, warehouse, duration_minutes: int) -> None:
        ambient = self.ambient_temperature(self.env.now)
        model = self.warehouse_thermal_models[warehouse.warehouse_id]
        warehouse.temperature_c = model.step(
            current_temperature_c=warehouse.temperature_c,
            duration_minutes=duration_minutes,
            cooling_on=warehouse.refrigeration_on,
            ambient_temperature_c=ambient,
        )
        for batch in warehouse.batches:
            if batch.status in {"STORED", "RESERVED"}:
                self._update_batch_exposure(
                    batch, warehouse.temperature_c, duration_minutes,
                    warehouse.warehouse_id,
                )
        if warehouse.temperature_c > 8.0:
            self.logger.event(
                self.env.now, warehouse.warehouse_id,
                "WAREHOUSE_TEMP_LIMIT_EXCEEDED",
                f"Warehouse temperature {warehouse.temperature_c:.2f}°C "
                "exceeds illustrative 8°C upper limit",
            )

    def record_truck_sensor(self, truck) -> None:
        self.logger.sensor(
            time_min=self.env.now,
            truck_id=truck.truck_id,
            temperature_c=truck.temperature_c,
            cooling_on=truck.cooling_on,
            location=truck.location,
            ambient_c=self.ambient_temperature(self.env.now),
            door_open=truck.door_open,
        )

    def record_warehouse_sensor(self, warehouse) -> None:
        self.logger.warehouse_sensor(
            time_min=self.env.now,
            warehouse_id=warehouse.warehouse_id,
            temperature_c=warehouse.temperature_c,
            refrigeration_on=warehouse.refrigeration_on,
            ambient_c=self.ambient_temperature(self.env.now),
        )

    def start(self, until_minute: int = 180) -> None:
        """Run the deterministic simulation once and retain its recorded telemetry."""
        if self._started:
            return
        self._started = True
        for truck in self.network.trucks.values():
            self.env.process(TruckProcess(self.env, truck, self).run())
        for warehouse in self.network.warehouses.values():
            self.env.process(WarehouseProcess(self.env, warehouse, self).run())

        injector = FaultInjector(self.env, self)
        self.env.process(
            injector.refrigeration_failure(
                truck_id="TR-02", start_minute=20, duration_minutes=40
            )
        )
        self.env.process(
            injector.warehouse_refrigeration_failure(
                warehouse_id="WH-02", start_minute=75, duration_minutes=30
            )
        )
        self.logger.event(
            self.env.now, "NETWORK", "SIMULATION_STARTED",
            "Day 21 telemetry-enabled cold-chain simulation started",
        )
        self.env.run(until=until_minute)
        self.logger.event(
            self.env.now, "NETWORK", "SIMULATION_ENDED",
            f"Simulation stopped at minute {until_minute}",
        )
        self._completed = True
        self.export_logs()

    def run(self, until_minute: int = 180) -> None:
        """Backward-compatible entry point used by the original CLI."""
        self.start(until_minute=until_minute)

    def export_logs(self) -> None:
        self.logger.export(self.output_dir)
