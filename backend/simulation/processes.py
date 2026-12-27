class TruckProcess:
    def __init__(self, env, truck, simulation) -> None:
        self.env = env
        self.truck = truck
        self.simulation = simulation

    def run(self):
        self.simulation.record_truck_sensor(self.truck)

        for destination_id in self.truck.route:
            route_result = self.simulation.route_planner.plan(
                self.truck.location, destination_id
            )
            self.simulation.logger.event(
                self.env.now, self.truck.truck_id, "DEPARTURE",
                f"Route={' -> '.join(route_result.nodes)}; "
                f"distance={route_result.distance_km:.1f} km; "
                f"estimated travel={route_result.travel_minutes} min",
            )

            travel_remaining = route_result.travel_minutes
            step = self.simulation.config.step_minutes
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

            # Simulate unloading with the cargo door open.
            self.truck.door_open = True
            door_duration = self.simulation.config.door_open_duration_minutes
            yield self.env.timeout(door_duration)
            self.simulation.update_truck_temperature(self.truck, door_duration)
            self.simulation.record_truck_sensor(self.truck)
            self.truck.door_open = False

            self.simulation.cargo_manager.deliver_for_location(
                self.truck, destination_id, self.env.now
            )

        self.simulation.logger.event(
            self.env.now, self.truck.truck_id, "ROUTE_COMPLETE",
            "All assigned delivery stops completed",
        )
