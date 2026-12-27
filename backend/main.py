from pathlib import Path

from backend.simulation.environment import ColdChainSimulation


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "outputs"
    output_dir.mkdir(exist_ok=True)

    simulation = ColdChainSimulation(seed=42, output_dir=output_dir)
    simulation.run(until_minute=180)
    simulation.export_logs()

    print("\n=== ColdChain Guardian: Day 4 run complete ===")
    print(f"Simulated time: {simulation.env.now:.0f} minutes")
    print(f"Truck sensor readings: {len(simulation.sensor_readings)}")
    print(f"Warehouse sensor readings: {len(simulation.logger.warehouse_readings)}")
    print(f"Events recorded: {len(simulation.events)}")

    print("\n--- Warehouse capacity ---")
    for warehouse in simulation.network.warehouses.values():
        print(
            f"{warehouse.warehouse_id}: used={warehouse.used_capacity}/"
            f"{warehouse.capacity_units}, available={warehouse.available_capacity}, "
            f"temperature={warehouse.temperature_c:.2f}°C"
        )

    print("\n--- Inventory status ---")
    for row in simulation.inventory_manager.inventory_snapshot():
        print(
            f"{row['batch_id']}: {row['status']}, "
            f"warehouse={row['warehouse_id']}, "
            f"destination={row['destination_id']}, "
            f"deadline={row['delivery_deadline_minute']}"
        )

    print(f"\\nCSV outputs: {output_dir}")


if __name__ == "__main__":
    main()
