class WarehouseProcess:
    """Periodic warehouse temperature observation and simple alarm generation."""

    def __init__(self, env, warehouse, simulation) -> None:
        self.env = env
        self.warehouse = warehouse
        self.simulation = simulation

    def run(self):
        interval = self.simulation.config.step_minutes
        while True:
            self.simulation.record_warehouse_sensor(self.warehouse)
            if not self.warehouse.refrigeration_on:
                self.warehouse.temperature_c += 0.15 * interval
            else:
                # Simplified recovery toward the configured warehouse setpoint.
                self.warehouse.temperature_c += (
                    (5.0 - self.warehouse.temperature_c) * 0.25
                )
            if self.warehouse.temperature_c > 8.0:
                self.simulation.logger.event(
                    self.env.now, self.warehouse.warehouse_id,
                    "WAREHOUSE_TEMP_LIMIT_EXCEEDED",
                    f"Warehouse temperature {self.warehouse.temperature_c:.2f}°C "
                    "exceeds illustrative 8°C upper limit",
                )
            yield self.env.timeout(interval)
