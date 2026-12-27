class WarehouseProcess:
    """Warehouse thermal simulation and batch exposure tracking."""

    def __init__(self, env, warehouse, simulation) -> None:
        self.env = env
        self.warehouse = warehouse
        self.simulation = simulation

    def run(self):
        interval = self.simulation.config.step_minutes
        while True:
            self.simulation.update_warehouse_temperature(
                self.warehouse, interval
            )
            self.simulation.record_warehouse_sensor(self.warehouse)
            yield self.env.timeout(interval)
