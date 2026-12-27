# Day 20 — Live Workflow Integration

Copy both `src/App.jsx` and `src/day20.css` from this ZIP into your existing `src/` folder, replacing/adding those files.

Run backend in Terminal 1:
```bash
python -m uvicorn backend.api.app:app --reload
```
Run frontend in Terminal 2:
```bash
npm run dev
```
Open `http://localhost:5173` and select **Approvals**. The default thread ID is `batch-demo-20`. Click **Start sample workflow**. The request body follows the Day 18 Swagger example schema. The workflow should pause for operator approval.

You can load an existing thread with **Load existing**. Approve/reject is enabled only when the API reports `AWAITING_OPERATOR_APPROVAL`.

Endpoints used: `GET /health`, `POST /api/v1/workflows/{thread_id}/start`, `GET /api/v1/workflows/{thread_id}`, `POST /api/v1/workflows/{thread_id}/decision`.

The current API is per-workflow. It does not expose a fleet list or live telemetry endpoint, so Fleet explicitly says it is not connected. The chart is labelled illustrative, not live.

Check production build:
```bash
npm run build
```
