# Day 19 — ColdChain Guardian frontend foundation

## Requirements
- Node.js 18.18+ or 20+
- Day 18 FastAPI backend running locally

## Setup
Open a terminal in this folder:

```bash
npm install
cp .env.example .env
npm run dev
```

Open the local URL printed by Vite (normally http://localhost:5173).

## Backend connection
The frontend uses `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`).
It calls:
- `GET /health` to show backend connection status
- `GET /api/v1/workflows/{thread_id}` to load an existing workflow
- `POST /api/v1/workflows/{thread_id}/decision` to submit an operator decision

The approval page requires an existing workflow thread ID. It does not start a new workflow because the exact Day 18 start-request schema should be taken from your backend's Swagger docs rather than guessed.

If the browser reports a CORS error, add the Vite origin `http://localhost:5173` to the FastAPI CORS allowlist in `backend/api/app.py`, then restart the API.

## Included pages
- Overview
- Batches
- Fleet
- AI agents
- Approvals

The dashboard chart and batch/fleet records are clearly illustrative UI data for this first frontend milestone. They are not live telemetry.

## Build check
```bash
npm run build
```
