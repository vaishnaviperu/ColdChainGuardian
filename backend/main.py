from pathlib import Path

from backend.simulation.environment import ColdChainSimulation


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "outputs"
    output_dir.mkdir(exist_ok=True)

    simulation = ColdChainSimulation(seed=42, output_dir=output_dir)
    simulation.run(until_minute=180)
    simulation.export_logs()

    print("\n=== ColdChain Guardian: Day 2 run complete ===")
    print(f"Simulated time: {simulation.env.now:.0f} minutes")
    print(f"Sensor readings: {len(simulation.sensor_readings)}")
    print(f"Events recorded: {len(simulation.events)}")
    print("\n--- Truck manifests ---")
    for truck in simulation.network.trucks.values():
        print(
            f"{truck.truck_id}: delivered location={truck.location}, "
            f"load={truck.load_units}/{truck.capacity_units}, "
            f"remaining={truck.remaining_capacity}, "
            f"temperature={truck.temperature_c:.2f}°C"
        )
    print("\n--- Batch statuses ---")
    for warehouse in simulation.network.warehouses.values():
        for batch in warehouse.batches:
            print(
                f"{batch.batch_id}: {batch.status}, "
                f"destination={batch.destination_id}, "
                f"truck={batch.assigned_truck_id}"
            )
    print(f"\\nCSV outputs: {output_dir}")


if __name__ == "__main__":
    main()
