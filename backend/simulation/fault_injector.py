import simpy


class FaultInjector:
    def __init__(self, env: simpy.Environment, simulation) -> None:
        self.env = env
        self.simulation = simulation

    def refrigeration_failure(
        self, truck_id: str, start_minute: int, duration_minutes: int
    ):
        yield self.env.timeout(start_minute)
        truck = self.simulation.network.trucks[truck_id]
        truck.cooling_on = False
        truck.refrigeration_status = "FAILED"
        truck.active_fault = "REFRIGERATION_FAILURE"
        self.simulation.logger.event(
            self.env.now, truck_id, "REFRIGERATION_FAILURE",
            f"Cooling disabled for {duration_minutes} minutes",
        )

        yield self.env.timeout(duration_minutes)
        truck.cooling_on = True
        truck.refrigeration_status = "RECOVERED"
        truck.active_fault = None
        self.simulation.logger.event(
            self.env.now, truck_id, "REFRIGERATION_RESTORED",
            "Cooling system restored by scripted simulation event",
        )
