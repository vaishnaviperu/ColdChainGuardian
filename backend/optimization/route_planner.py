from dataclasses import dataclass

import networkx as nx

from backend.config import BENGALURU_NETWORK
from backend.integrations.routing_client import fetch_route


@dataclass(frozen=True)
class RouteResult:
    nodes: list[str]
    distance_km: float
    travel_minutes: int


class RoutePlanner:
    """
    Route planner supporting two modes:

    1. Synthetic mode: reproducible demo road graph.
    2. OSRM mode: road routes from OpenStreetMap data.

    OSRM duration is an estimated routing duration, not live traffic.
    """

    def __init__(self, use_osrm: bool = False) -> None:
        self.use_osrm = use_osrm
        self.graph = nx.Graph()

        self.coordinates = {}

        for item in BENGALURU_NETWORK["warehouses"]:
            self.coordinates[item["id"]] = {
                "name": item["name"],
                "longitude": item["longitude"],
                "latitude": item["latitude"],
            }

        for item in BENGALURU_NETWORK["delivery_locations"]:
            self.coordinates[item["id"]] = {
                "name": item["name"],
                "longitude": item["longitude"],
                "latitude": item["latitude"],
            }

        if not self.use_osrm:
            self._add_edges()

    def _add_edges(self) -> None:
        """Original synthetic graph retained for baseline experiments."""

        edges = [
            ("WH-01", "DL-01", 12.0, 28),
            ("DL-01", "DL-02", 9.0, 24),
            ("WH-01", "DL-02", 18.0, 30),
            ("WH-01", "DL-03", 15.0, 30),
            ("DL-03", "DL-04", 10.0, 24),
            ("WH-01", "DL-04", 24.0, 28),
            ("WH-02", "DL-05", 20.0, 30),
            ("WH-02", "DL-04", 18.0, 26),
            ("DL-04", "DL-05", 16.0, 25),
            ("DL-02", "DL-03", 14.0, 25),
        ]

        for origin, destination, distance_km, speed_kmph in edges:
            minutes = max(1, round(distance_km / speed_kmph * 60))

            self.graph.add_edge(
                origin,
                destination,
                distance_km=distance_km,
                travel_minutes=minutes,
                weight=minutes,
            )

    def _plan_osrm(
        self,
        origin: str,
        destination: str,
    ) -> RouteResult:
        """Fetch a road route using OSRM and OpenStreetMap data."""

        origin_data = self.coordinates[origin]
        destination_data = self.coordinates[destination]

        payload = fetch_route(
            origin_data,
            destination_data,
        )

        route = payload["routes"][0]

        distance_km = route["distance"] / 1000
        travel_minutes = round(route["duration"] / 60)

        return RouteResult(
            nodes=[origin, destination],
            distance_km=round(distance_km, 2),
            travel_minutes=travel_minutes,
        )

    def plan(self, origin: str, destination: str) -> RouteResult:

        if origin not in self.coordinates:
            raise ValueError(f"Unknown route node: {origin}")

        if destination not in self.coordinates:
            raise ValueError(f"Unknown route node: {destination}")

        if origin == destination:
            return RouteResult(
                nodes=[origin],
                distance_km=0.0,
                travel_minutes=0,
            )

        if self.use_osrm:
            return self._plan_osrm(origin, destination)

        if origin not in self.graph or destination not in self.graph:
            raise ValueError(
                f"No synthetic route available: {origin} to {destination}"
            )

        path = nx.shortest_path(
            self.graph,
            origin,
            destination,
            weight="weight",
        )

        distance = 0.0
        minutes = 0

        for start, end in zip(path, path[1:]):
            edge = self.graph[start][end]
            distance += edge["distance_km"]
            minutes += edge["travel_minutes"]

        return RouteResult(
            nodes=path,
            distance_km=round(distance, 2),
            travel_minutes=minutes,
        )