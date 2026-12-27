import csv
from pathlib import Path
from typing import Any


class EventLogger:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []
        self.sensor_readings: list[dict[str, Any]] = []
        self.warehouse_readings: list[dict[str, Any]] = []
        self.batch_exposure_readings: list[dict[str, Any]] = []

    def event(self, time_min: float, entity_id: str, event_type: str, details: str) -> None:
        self.events.append({
            "time_min": round(time_min, 2),
            "entity_id": entity_id,
            "event_type": event_type,
            "details": details,
        })

    def sensor(
        self, time_min: float, truck_id: str, temperature_c: float,
        cooling_on: bool, location: str, ambient_c: float,
        door_open: bool = False,
    ) -> None:
        self.sensor_readings.append({
            "time_min": round(time_min, 2),
            "truck_id": truck_id,
            "temperature_c": temperature_c,
            "cooling_on": cooling_on,
            "door_open": door_open,
            "location": location,
            "ambient_temperature_c": ambient_c,
        })

    def warehouse_sensor(
        self, time_min: float, warehouse_id: str, temperature_c: float,
        refrigeration_on: bool, ambient_c: float,
    ) -> None:
        self.warehouse_readings.append({
            "time_min": round(time_min, 2),
            "warehouse_id": warehouse_id,
            "temperature_c": round(temperature_c, 3),
            "refrigeration_on": refrigeration_on,
            "ambient_temperature_c": round(ambient_c, 3),
        })

    def batch_exposure(
        self, time_min: float, batch_id: str, source_id: str,
        temperature_c: float, exposure_c_min: float,
        excursion_minutes: float, temperature_status: str,
    ) -> None:
        self.batch_exposure_readings.append({
            "time_min": round(time_min, 2),
            "batch_id": batch_id,
            "source_id": source_id,
            "temperature_c": round(temperature_c, 3),
            "cumulative_exposure_c_min": round(exposure_c_min, 4),
            "excursion_minutes": round(excursion_minutes, 2),
            "temperature_status": temperature_status,
        })

    @staticmethod
    def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    def export(self, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        self._write_csv(output_dir / "events.csv", self.events)
        self._write_csv(output_dir / "sensor_readings.csv", self.sensor_readings)
        self._write_csv(output_dir / "warehouse_readings.csv", self.warehouse_readings)
        self._write_csv(
            output_dir / "batch_exposure_readings.csv",
            self.batch_exposure_readings,
        )
