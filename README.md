
# ColdChain Guardian
### Autonomous AI-Driven Cold Chain Monitoring, Risk Assessment and Recovery Planning

ColdChain Guardian is a software-based intelligent cold-chain logistics platform designed to monitor simulated pharmaceutical shipments, identify temperature-related risks, and support recovery decisions through a hybrid architecture combining simulation, machine learning, optimisation and multi-agent AI.

The platform integrates environmental weather forecasts and road-network routing context into cold-chain risk assessment and recovery planning. It also provides an interactive logistics dashboard for monitoring batches, fleet operations, warehouses, AI agents and operational decisions.

> **Project scope:** This is a research and simulation platform. It does not connect to physical IoT devices, control real refrigeration equipment, or make clinical or pharmaceutical product-release decisions.

---

## Key Features

- **Cold-chain simulation:** Discrete-event simulation of refrigerated warehouses, trucks, shipments and delivery locations.
- **Temperature monitoring:** Thermal modelling, sensor telemetry and simulated refrigeration failures.
- **ML-based anomaly detection:** Experimental machine-learning models for identifying potential temperature anomalies.
- **Multi-agent AI architecture:** Specialised agents for monitoring, risk assessment, inventory prioritisation, recovery planning and execution verification.
- **Context-aware risk assessment:** Combines sensor-derived risk with environmental and route context.
- **Weather intelligence:** Integrates weather forecast data for Bengaluru using Open-Meteo.
- **Route intelligence:** Uses OpenStreetMap road-network data and OSRM route estimates.
- **Recovery planning:** Evaluates recovery options using risk, deadline, capacity and operational cost considerations.
- **Human approval workflow:** Keeps operational recovery decisions subject to human approval.
- **Interactive dashboard:** React-based logistics control tower with batch, fleet, warehouse, agent, approval and context intelligence views.
- **Research analytics:** Model evaluation, temporal validation, calibration, threshold analysis and comparative recovery experiments.

---

## System Architecture

```text
                 COLDCHAIN GUARDIAN
                         |
          +--------------+--------------+
          |                             |
    Simulation Engine              External Context
          |                             |
    +-----+------+               +------+------+
    |            |               |             |
 Warehouses    Trucks         Weather       Routing
    |            |             API           API
    +-----+------+               +------+------+
          |                             |
          +-------------+---------------+
                        |
                Monitoring Layer
                        |
               ML Anomaly Detection
                        |
                Multi-Agent System
                        |
          +-------------+-------------+
          |             |             |
       Risk         Inventory      Recovery
    Assessment    Prioritisation   Planning
          |             |             |
          +-------------+-------------+
                        |
               Human Approval
                        |
             Execution Verification
                        |
                 FastAPI Backend
                        |
                React Dashboard
```

### Multi-Agent Components

| Component | Responsibility |
|---|---|
| Monitoring | Observes simulated shipment telemetry |
| Risk Assessment | Evaluates temperature-related risk |
| Context-Aware Risk | Adds weather and route context |
| Inventory Prioritisation | Prioritises affected inventory |
| Recovery Planning | Evaluates alternative recovery options |
| Execution Verification | Simulates and verifies approved actions |
| Orchestration | Coordinates agents and workflow execution |

---

## Technology Stack

**Backend and simulation**
- Python
- FastAPI
- SimPy
- NumPy and Pandas
- NetworkX
- LangGraph

**Machine learning and analytics**
- Scikit-learn
- Pandas
- NumPy
- Matplotlib

**Optimisation and integrations**
- OR-Tools
- Open-Meteo Weather API
- OSRM Routing API
- OpenStreetMap

**Frontend**
- React
- Vite
- Tailwind CSS
- Recharts
- Leaflet

**Testing**
- Pytest

---

## Research and Experimental Work

The project includes two complementary research directions.

### 1. ML-Based Temperature Anomaly Detection

An experimental ML pipeline investigates early warning and anomaly detection using shipment temperature data.

Research activities include:
- Dataset profiling and preparation
- Shipment-level validation
- Model comparison
- Probability calibration
- Decision threshold optimisation
- Temporal validation
- False-alert and missed-event analysis
- Model explainability

### 2. Context-Aware Cold-Chain Risk and Recovery

The second research direction investigates whether real-world environmental and routing context can improve risk assessment and recovery decisions compared with fixed simulation conditions.

The Bengaluru case study incorporates:
- Weather forecast context from Open-Meteo
- Road-network route estimates from OSRM
- Context-aware risk assessment
- Synthetic versus OSRM route comparison
- Recovery feasibility analysis

**Research question:**

Does incorporating real-world weather and routing context improve cold-chain risk assessment and recovery decisions compared with a simulation using fixed environmental conditions?

### Important data distinction

The ML research dataset includes strawberry transportation data. It is used as a research benchmark for temperature-related anomaly analysis, not as pharmaceutical shipment data or validated pharmaceutical stability evidence.

The Bengaluru network represents simulated logistics locations. These locations are not verified pharmaceutical warehouses or medical facilities.

---

## Dashboard

The interactive dashboard provides a central interface for monitoring and interacting with the simulation.

Main sections:
- Overview
- Batches
- Fleet
- Warehouses
- AI Agents
- Approvals
- Context Intelligence

The Context Intelligence section includes weather forecast information, a Bengaluru network map, route estimates and context-aware risk assessment.

---

## Project Setup

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/vaishnaviperu/ColdChainGuardian.git
cd ColdChainGuardian
```

### 2. Set up the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Configure optional integrations if required. Do not commit actual credentials or API keys.

### 4. Install frontend dependencies

```bash
npm install
```

---

## Running the Application

Run the backend from the project root:

```bash
python -m uvicorn backend.api.app:app --reload
```

Backend API:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

In a separate terminal, activate the frontend environment if needed, then run:

```bash
npm run dev
```

Open the local URL displayed by Vite in your terminal.

### Running the simulation independently

```bash
python -m backend.main
```

---

## API Endpoints

The context intelligence API includes:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/context/weather` | Retrieve stored weather forecast context |
| GET | `/api/v1/context/route` | Estimate a route between network locations |
| POST | `/api/v1/context/assess` | Perform context-aware risk assessment |

Additional simulation and workflow endpoints are available through the FastAPI documentation at `/docs`.

---

## Testing

Run the backend test suite:

```bash
python -m pytest -q
```

The latest recorded validation completed with **135 passing tests**.

Build the frontend:

```bash
npm run build
```

---

# Documentation

This directory contains the development history, research documentation and API reference for ColdChain Guardian.

## Development Documentation

Detailed implementation notes and milestones from the initial simulation through the multi-agent architecture.

| Stage | Documentation |
|---|---|
| Days 2–9 | [Simulation and ML foundations](development/DAY2_README.md) |
| Days 10–13 | [Risk, inventory and recovery agents](development/DAY10_README.md) |
| Days 14–18 | [Agent orchestration and API development](development/DAY14_README.md) |

See the complete development documentation in [`development/`](development/).

## Research Documentation

| Stage | Documentation |
|---|---|
| Day 19 | [Temporal validation](research/README_DAY19.md) |
| Day 20 | [Temporal error analysis](research/README_DAY20.md) |
| Day 21 | [Research consolidation](research/DAY21_README.md) |

## API Reference

- [Day 21 API Reference](api/DAY21_API_REFERENCE.md)

For current API endpoints, also refer to the interactive FastAPI documentation at `/docs` when the backend is running.

## Main Project

Return to the [ColdChain Guardian README](../README.md) for the project overview, architecture, setup instructions, research scope and limitations.


## Repository Structure

```text
ColdChainGuardian/
|
|-- backend/
|   |-- agents/
|   |-- analytics/
|   |-- api/
|   |-- config/
|   |-- integrations/
|   |-- models/
|   |-- optimization/
|   |-- orchestration/
|   |-- simulation/
|
|-- data/
|   |-- external/
|   |   |-- routing/
|   |   |-- weather/
|   |-- processed/
|
|-- outputs/
|
|-- src/
|   |-- components/
|   |-- App.jsx
|   |-- styles.css
|
|-- tests/
|
|-- docs/
|
|-- .env.example
|-- .gitignore
|-- package.json
|-- requirements.txt
|-- README.md
```

---

## Limitations and Responsible Use

- The simulator uses illustrative thermal and product-temperature assumptions.
- It is not validated pharmaceutical stability software.
- Weather information represents forecasts, not necessarily observed conditions.
- OSRM route durations are routing-engine estimates and do not represent live traffic.
- The Bengaluru logistics network uses representative simulated locations, not verified facilities.
- The ML benchmark data is not pharmaceutical shipment data.
- Risk scores and context scores are experimental and require further validation.
- Recovery recommendations are decision-support outputs, not autonomous real-world actions.
- Product isolation and release decisions require appropriate authorised assessment.

---

## Future Improvements

- Integration of additional real-world environmental datasets.
- More extensive evaluation across weather and routing scenarios.
- Improved context-aware ML models.
- Multi-resource recovery optimisation.
- Expanded agent coordination and decision traceability.
- More comprehensive research validation.

*ColdChain Guardian — Intelligent monitoring and decision support for temperature-sensitive logistics.*
