
# ColdChain Guardian

### Autonomous AI-Driven Cold Chain Monitoring, Risk Assessment and Recovery Planning

ColdChain Guardian is an intelligent, software-based cold-chain logistics platform designed to monitor simulated pharmaceutical shipments, identify temperature-related risks and support recovery decisions.

It combines discrete-event simulation, machine learning, optimisation and multi-agent AI to provide an integrated decision-support system for temperature-sensitive logistics.

The platform incorporates environmental weather forecasts and road-network routing context into risk assessment and recovery planning. An interactive logistics dashboard provides visibility into shipment batches, fleet operations, warehouses, AI agents and operational decisions.

> **Project scope:** ColdChain Guardian is a research and simulation platform. It does not connect to physical IoT devices, control real refrigeration equipment or make pharmaceutical product-release decisions.

---

## Key Features

- **Cold-chain simulation:** Simulates refrigerated warehouses, trucks, shipments and delivery locations.
- **Temperature monitoring:** Models thermal behaviour, sensor telemetry and simulated refrigeration failures.
- **ML-based anomaly detection:** Uses experimental machine-learning models to identify potential temperature anomalies.
- **Multi-agent AI architecture:** Coordinates specialised agents for monitoring, risk assessment, inventory prioritisation, recovery planning and execution verification.
- **Context-aware risk assessment:** Combines sensor-derived risk with environmental and route context.
- **Weather intelligence:** Integrates Bengaluru weather forecast data using Open-Meteo.
- **Route intelligence:** Uses OpenStreetMap road-network data and OSRM route estimates.
- **Recovery planning:** Evaluates recovery options using risk reduction, delivery deadlines, capacity and operational cost.
- **Human approval workflow:** Keeps operational recovery decisions subject to human approval.
- **Interactive dashboard:** Provides batch, fleet, warehouse, AI agent, approval and context intelligence views.
- **Research analytics:** Includes model evaluation, temporal validation, probability calibration, threshold analysis and comparative recovery experiments.

---

## System Architecture

```text
                    COLDCHAIN GUARDIAN
                            |
             +--------------+--------------+
             |                             |
       Simulation Engine              External Context
             |                             |
      +------+------+               +------+------+
      |             |               |             |
  Warehouses      Trucks          Weather       Routing
      |             |               API           API
      +------+------+               +------+------+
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
| Context-Aware Risk | Incorporates weather and route context |
| Inventory Prioritisation | Prioritises affected inventory |
| Recovery Planning | Evaluates alternative recovery options |
| Execution Verification | Simulates and verifies approved actions |
| Orchestration | Coordinates agents and workflow execution |

---

## Technology Stack

### Backend and Simulation
- Python
- FastAPI
- SimPy
- NumPy
- Pandas
- NetworkX
- LangGraph

### Machine Learning and Analytics
- Scikit-learn
- NumPy
- Pandas
- Matplotlib

### Optimisation and External Integrations
- OR-Tools
- Open-Meteo Weather API
- OSRM Routing API
- OpenStreetMap

### Frontend
- React
- Vite
- JavaScript
- CSS3
- Recharts
- Leaflet
- React Leaflet

### Testing
- Pytest

---

## Research and Experimental Work

ColdChain Guardian includes two complementary research directions.

### 1. ML-Based Temperature Anomaly Detection

An experimental machine-learning pipeline investigates early warning and anomaly detection using shipment temperature data.

Research activities include:

- Dataset profiling and preparation
- Shipment-level validation
- Machine-learning model comparison
- Probability calibration
- Decision threshold optimisation
- Temporal validation
- False-alert and missed-event analysis
- Model explainability

The research evaluates model behaviour beyond basic classification accuracy, including temporal generalisation and event-level performance.

### 2. Context-Aware Cold-Chain Risk and Recovery

The second research direction investigates whether incorporating real-world environmental and routing context can improve cold-chain risk assessment and recovery decisions compared with fixed simulation conditions.

The Bengaluru case study incorporates:

- Weather forecast context from Open-Meteo
- Road-network route estimates from OSRM
- Context-aware risk assessment
- Synthetic versus OSRM route comparison
- Recovery feasibility analysis

**Research Question**

Does incorporating real-world weather and routing context improve cold-chain risk assessment and recovery decisions compared with a simulation using fixed environmental conditions?

### Important Data Distinction

The ML research dataset includes strawberry transportation data. It is used as a research benchmark for temperature-related anomaly analysis, not as pharmaceutical shipment data or validated pharmaceutical stability evidence.

The Bengaluru logistics network uses representative simulated locations. These locations are not verified pharmaceutical warehouses or medical facilities.

---

## Interactive Dashboard

The React-based dashboard provides a central interface for monitoring and interacting with the simulation.

### Dashboard Sections

1. **Overview** – Operational summary and simulation monitoring.
2. **Batches** – Shipment and inventory information.
3. **Fleet** – Simulated truck operations.
4. **Warehouses** – Warehouse and storage information.
5. **AI Agents** – Agent activity and decision-support information.
6. **Approvals** – Human approval workflow.
7. **Context Intelligence** – Weather forecasts, Bengaluru network map, route estimates and context-aware risk assessment.

---

## Project Setup

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/vaishnaviperu/ColdChainGuardian.git
cd ColdChainGuardian
```

### 2. Set Up the Python Environment

```bash
python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

For Windows PowerShell, activate the environment using:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Configure optional integrations if required. Never commit actual credentials or API keys.

### 4. Install Frontend Dependencies

```bash
npm install
```

---

## Running the Application

### Start the Backend

From the project root:

```bash
python -m uvicorn backend.api.app:app --reload
```

Backend:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### Start the Frontend

Open a separate terminal in the project root:

```bash
npm run dev
```

Open the local URL displayed by Vite.

### Run the Simulation Independently

```bash
python -m backend.main
```

---

## API Endpoints

The Context Intelligence module provides the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/context/weather` | Retrieve stored weather forecast context |
| GET | `/api/v1/context/route` | Estimate a route between network locations |
| POST | `/api/v1/context/assess` | Perform context-aware risk assessment |

Additional simulation and workflow endpoints are documented through the interactive FastAPI interface at `/docs`.

---

## Testing and Validation

### Run Backend Tests

```bash
python -m pytest -q
```

The latest recorded backend test run completed successfully:

**135 tests passed.**

### Build the Frontend

```bash
npm run build
```

This generates the production frontend build using Vite.

---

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
|   |-- api/
|   |-- development/
|   |-- research/
|   |-- README.md
|
|-- .env.example
|-- .gitignore
|-- package.json
|-- package-lock.json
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
- Improved context-aware machine-learning models.
- Multi-resource recovery optimisation.
- Expanded agent coordination and decision traceability.
- More comprehensive research validation.

---

*ColdChain Guardian — Intelligent monitoring and decision support for temperature-sensitive logistics.*
