from dataclasses import dataclass

import networkx as nx


@dataclass(frozen=True)
class RouteResult:
    nodes: list[str]
    distance_km: float
    travel_minutes: int


class RoutePlanner:
    """Small synthetic road graph. Distances and speeds are demo assumptions."""

    def __init__(self) -> None:
        self.graph = nx.Graph()
        self._add_edges()

    def _add_edges(self) -> None:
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

    def plan(self, origin: str, destination: str) -> RouteResult:
        if origin not in self.graph or destination not in self.graph:
            raise ValueError(f"Unknown route node: {origin} or {destination}")
        path = nx.shortest_path(
            self.graph, origin, destination, weight="weight"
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
