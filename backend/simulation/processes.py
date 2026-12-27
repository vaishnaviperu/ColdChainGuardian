import simpy


class TruckProcess:
    def __init__(self, env, truck, simulation) -> None:
        self.env = env
        self.truck = truck
        self.simulation = simulation

    def run(self):
        step = self.simulation.config.step_minutes
        route = self.truck.route

        # Sensor observation at the initial depot.
        self.simulation.record_truck_sensor(self.truck)
        for destination_id in route:
            travel_remaining = self.simulation.travel_minutes(self.truck.location, destination_id)
            self.simulation.logger.event(
                self.env.now, self.truck.truck_id, "DEPARTURE",
                f"Departed {self.truck.location} for {destination_id}; "
                f"estimated travel={travel_remaining} minutes",
            )

            while travel_remaining > 0:
                interval = min(step, travel_remaining)
                yield self.env.timeout(interval)
                travel_remaining -= interval
                self.simulation.update_truck_temperature(self.truck, interval)
                self.simulation.record_truck_sensor(self.truck)

            self.truck.location = destination_id
            self.truck.current_stop_index += 1
            self.simulation.logger.event(
                self.env.now, self.truck.truck_id, "ARRIVAL",
                f"Arrived at {destination_id}",
            )

        self.simulation.logger.event(
            self.env.now, self.truck.truck_id, "ROUTE_COMPLETE",
            "All assigned delivery stops completed",
        )
