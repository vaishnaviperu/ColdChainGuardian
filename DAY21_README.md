# ColdChain Guardian — Day 21

## What changed

Day 21 connects the existing SimPy simulation logs to the FastAPI API and React dashboard.

### Backend
- Added `SimulationService`, which owns one deterministic simulation instance per API process.
- Added fleet, warehouse, batch, telemetry, incident and simulation-control endpoints.
- Preserved the existing Day 18 human-approval workflow endpoints.
- Preserved the CORS configuration for the local Vite frontend.
- `ColdChainSimulation.start()` schedules the SimPy processes once, runs the configured 180 simulated minutes, and exports CSV logs.
- The simulation keeps references to all six seeded batches so delivered batches remain visible in the API.

### Frontend
- Replaced the Day 20 illustrative temperature chart with recorded truck sensor readings.
- Added fleet, warehouse and batch monitoring pages.
- Added simulation start and refresh controls.
- Added recorded incident list.
- Preserved the existing workflow approval interface and Day 20 CSS.

## Important data distinction

This is still a software simulation. The dashboard shows actual readings generated and recorded by the SimPy model, not physical IoT sensors or real pharmaceutical shipment data. Product temperature ranges and seeded incidents are illustrative.

The simulation runs its configured 180 simulated minutes when `POST /api/v1/simulation/start` is called. It is a deterministic batch simulation, not a continuously running real-time IoT stream. Refresh retrieves the already recorded simulation data.

## Installation

From the project root, extract/copy the update so that these files replace or are added at the matching paths:

- `backend/simulation/environment.py` (replace)
- `backend/api/app.py` (replace)
- `backend/api/simulation_service.py` (add)
- `src/App.jsx` (replace)
- `src/day21.css` (add)
- `tests/test_day21_simulation_service.py` (add)

The existing `src/day20.css` is still used and must remain in place.

## Run

Terminal 1 — backend:

```bash
python -m uvicorn backend.api.app:app --reload
```

Terminal 2 — frontend:

```bash
npm run dev
```

Open `http://localhost:5173`.

Click **Run simulation**. The API runs the 180-minute SimPy scenario and exposes its recorded telemetry. Then inspect Overview, Fleet, Warehouses and Batches.

## API endpoints

- `POST /api/v1/simulation/start`
- `GET /api/v1/simulation/status`
- `GET /api/v1/fleet`
- `GET /api/v1/warehouses`
- `GET /api/v1/batches`
- `GET /api/v1/telemetry/trucks?limit=5000`
- `GET /api/v1/telemetry/warehouses?limit=5000`
- `GET /api/v1/incidents`

Existing workflow endpoints remain available:
- `POST /api/v1/workflows/{thread_id}/start`
- `GET /api/v1/workflows/{thread_id}`
- `POST /api/v1/workflows/{thread_id}/decision`

## Verify

```bash
python -m pytest -q
npm run build
```

The new tests check the service lifecycle, expected fleet/warehouse/batch counts and telemetry availability.
