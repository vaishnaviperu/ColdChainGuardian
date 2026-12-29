
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data/external/routing"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OSRM_BASE_URL = "https://router.project-osrm.org"

# Coordinates are longitude, latitude.
# Temporary integration test endpoints only.

ORIGIN = {
    "name": "Vidhana Soudha",
    "longitude": 77.5907,
    "latitude": 12.9796,
}

DESTINATION = {
    "name": "Kempegowda International Airport",
    "longitude": 77.7066,
    "latitude": 13.1986,
}


# --------------------------------------------------
# OSRM REQUEST
# --------------------------------------------------

def fetch_route(origin, destination):

    coordinates = (
        f"{origin['longitude']},{origin['latitude']};"
        f"{destination['longitude']},{destination['latitude']}"
    )

    url = (
        f"{OSRM_BASE_URL}/route/v1/driving/"
        f"{quote(coordinates, safe=',;')}"
        "?overview=full"
        "&geometries=geojson"
        "&steps=true"
        "&alternatives=false"
    )

    request = Request(
        url,
        headers={
            "User-Agent": "ColdChainGuardian/1.0"
        },
    )

    print("\nConnecting to OSRM...")
    print("Origin:", origin["name"])
    print("Destination:", destination["name"])

    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as error:
        raise RuntimeError(
            f"OSRM HTTP error: {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"OSRM connection failed: {error.reason}"
        ) from error

    if payload.get("code") != "Ok":
        raise RuntimeError(
            f"OSRM returned: {payload.get('code')}"
        )

    if not payload.get("routes"):
        raise RuntimeError("No route returned by OSRM.")

    return payload


# --------------------------------------------------
# PROCESS ROUTE
# --------------------------------------------------

def process_route(payload):

    route = payload["routes"][0]

    distance_m = route["distance"]
    duration_s = route["duration"]

    geometry = route["geometry"]

    if geometry.get("type") != "LineString":
        raise ValueError("Unexpected route geometry.")

    coordinates = geometry.get("coordinates", [])

    if len(coordinates) < 2:
        raise ValueError("Route geometry is incomplete.")

    summary = {
        "origin": ORIGIN["name"],
        "destination": DESTINATION["name"],
        "distance_km": round(distance_m / 1000, 3),
        "duration_minutes": round(duration_s / 60, 2),
        "duration_seconds": round(duration_s, 2),
        "route_geometry_type": geometry["type"],
        "route_coordinate_count": len(coordinates),
        "profile": "driving",
        "routing_source": "OSRM",
        "road_network_source": "OpenStreetMap",
        "attribution": "© OpenStreetMap contributors",
        "retrieved_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    return summary, geometry


# --------------------------------------------------
# SAVE RESULTS
# --------------------------------------------------

def save_results(payload, summary, geometry):

    raw_path = OUTPUT_DIR / "bengaluru_test_route_raw.json"

    geojson_path = OUTPUT_DIR / "bengaluru_test_route.geojson"

    summary_path = OUTPUT_DIR / "bengaluru_test_route_summary.json"

    with open(raw_path, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)

    feature_collection = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": summary,
                "geometry": geometry,
            }
        ],
    }

    with open(
        geojson_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(feature_collection, file, indent=2)

    with open(
        summary_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=2)

    return raw_path, geojson_path, summary_path


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n" + "=" * 65)
    print("COLDCHAIN GUARDIAN - DAY 23")
    print("OPENSTREETMAP ROUTING INTEGRATION")
    print("=" * 65)

    payload = fetch_route(
        ORIGIN,
        DESTINATION,
    )

    summary, geometry = process_route(payload)

    raw_path, geojson_path, summary_path = save_results(
        payload,
        summary,
        geometry,
    )

    print("\nROUTE INTEGRATION SUCCESSFUL")
    print("-" * 65)

    print("Origin:", summary["origin"])
    print("Destination:", summary["destination"])

    print(
        "Road distance:",
        summary["distance_km"],
        "km",
    )

    print(
        "Estimated duration:",
        summary["duration_minutes"],
        "minutes",
    )

    print(
        "Route coordinates:",
        summary["route_coordinate_count"],
    )

    print("\nGenerated files:")
    print(raw_path)
    print(geojson_path)
    print(summary_path)

    print("\nAttribution:", summary["attribution"])

    print("\nDAY 23 ROUTING INTEGRATION COMPLETED")


if __name__ == "__main__":
    main()

