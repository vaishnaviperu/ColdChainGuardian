from pathlib import Path

import numpy as np
import simpy

from backend.config import SimulationConfig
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
        self.logger = EventLogger()
        self.route_planner = RoutePlanner()
        self.cargo_manager = CargoManager(self.network, self.logger)
        self.inventory_manager = InventoryManager(self.network, self.logger)

        self.thermal_models = {
            truck_id: ThermalModel(
                ambient_temperature_c=self.config.ambient_temperature_c,
                tau_minutes=90.0,
                cooling_rate_c_per_min=-0.32,
            )
            for truck_id in self.network.trucks
        }
        self.output_dir = output_dir or Path("outputs")
        self._load_initial_cargo()

    @property
    def events(self):
        return self.logger.events

    @property
    def sensor_readings(self):
        return self.logger.sensor_readings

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

    def update_truck_temperature(self, truck, duration_minutes: int) -> None:
        model = self.thermal_models[truck.truck_id]
        previous = truck.temperature_c
        truck.temperature_c = model.step(
            current_temperature_c=truck.temperature_c,
            duration_minutes=duration_minutes,
            cooling_on=truck.cooling_on,
        )
        if not truck.cooling_on and truck.temperature_c > previous:
            self.logger.event(
                self.env.now, truck.truck_id, "TEMPERATURE_RISING",
                f"Temperature increased from {previous:.2f}°C "
                f"to {truck.temperature_c:.2f}°C during cooling failure",
            )

    def record_truck_sensor(self, truck) -> None:
        self.logger.sensor(
            time_min=self.env.now,
            truck_id=truck.truck_id,
            temperature_c=truck.temperature_c,
            cooling_on=truck.cooling_on,
            location=truck.location,
            ambient_c=self.config.ambient_temperature_c,
        )

    def record_warehouse_sensor(self, warehouse) -> None:
        self.logger.warehouse_sensor(
            time_min=self.env.now,
            warehouse_id=warehouse.warehouse_id,
            temperature_c=warehouse.temperature_c,
            refrigeration_on=warehouse.refrigeration_on,
        )

    def run(self, until_minute: int = 180) -> None:
        for truck in self.network.trucks.values():
            self.env.process(TruckProcess(self.env, truck, self).run())
        for warehouse in self.network.warehouses.values():
            self.env.process(
                WarehouseProcess(self.env, warehouse, self).run()
            )

        injector = FaultInjector(self.env, self)
        self.env.process(
            injector.refrigeration_failure(
                truck_id="TR-02", start_minute=20, duration_minutes=40
            )
        )
        self.logger.event(
            self.env.now, "NETWORK", "SIMULATION_STARTED",
            "Day 3 inventory and warehouse monitoring simulation started",
        )
        self.env.run(until=until_minute)
        self.logger.event(
            self.env.now, "NETWORK", "SIMULATION_ENDED",
            f"Simulation stopped at minute {until_minute}",
        )

    def export_logs(self) -> None:
        self.logger.export(self.output_dir)
