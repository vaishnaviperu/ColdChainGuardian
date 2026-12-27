# ColdChain Guardian — Day 1 Starter

A software simulation foundation for pharmaceutical cold-chain logistics.

## Network
- 2 refrigerated warehouses
- 3 refrigerated trucks
- 5 delivery locations
- Configurable product temperature profiles and inventory batches
- SimPy discrete-event simulation, NumPy thermal model, CSV event log

> The thermal model and product profiles are illustrative simulation assumptions, not validated pharmaceutical stability guidance. Temperature excursions are flagged for authorised assessment; the simulator does not make product release/discard decisions.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate       # Windows PowerShell

python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env             # optional; Gemini is not needed on Day 1
```

## Run

From the project root:

```bash
python -m backend.main
```

CSV logs are written to `outputs/`.

## What Day 1 demonstrates
- A 2-warehouse / 3-truck / 5-delivery-site network
- Truck movement in discrete simulation time
- First-order temperature response
- A scripted refrigeration failure and recovery
- Sensor readings and event logging

## Next
Day 2 will add richer route/network modelling and explicit inventory transfer/capacity constraints. Later phases add ML-based anomaly/risk prediction, tool-using agents, constrained recovery planning, Gemini explanations, FastAPI and a React dashboard.
