# ColdChain Guardian: Intelligent Cold-Chain Monitoring and Autonomous Decision-Support System

**Final Research Report — Day 28**

**Project:** ColdChain Guardian  
**Research focus:** Predictive risk assessment, context-aware monitoring and autonomous recovery decision support  
**Geographical case study:** Bengaluru, Karnataka, India  
**Project type:** Software-based simulation and machine-learning research

---

# Abstract

ColdChain Guardian is a software-based intelligent cold-chain monitoring and decision-support system designed to investigate how machine learning, environmental context and autonomous agents can support the monitoring and management of temperature-sensitive goods.

The project combines two complementary research tracks. The first develops and evaluates machine-learning models using synthetic cold-chain telemetry generated through a controlled simulation. The second investigates early warning of future risk-level transitions using a real strawberry cold-chain transportation dataset.

The system also integrates external weather forecasts and road-network routing estimates for a simulated Bengaluru logistics network. A context-aware risk assessment component combines sensor-based risk results with environmental and route-related context. A recovery planning component evaluates alternative resources and recovery options, while an operator approval mechanism retains human oversight.

The project includes a FastAPI backend, a React-based logistics dashboard, simulation components, machine-learning experiments and automated tests. The results demonstrate the feasibility of integrating predictive monitoring with context-aware decision support in a simulated environment. However, the available evidence does not establish real-world pharmaceutical performance, regulatory compliance or validated autonomous control.

**Keywords:** Cold chain, machine learning, anomaly detection, predictive monitoring, multi-agent systems, weather integration, route optimisation, recovery planning, decision support.

---

# 1. Introduction

Cold-chain logistics involves transporting and storing temperature-sensitive products under controlled environmental conditions. Temperature deviations, refrigeration failures, delays and operational disruptions can affect the condition of transported goods.

Traditional monitoring systems primarily depend on sensor readings and predefined thresholds. Although these methods are useful for identifying abnormal conditions, they may not adequately account for future risk, environmental conditions or route-related delays.

ColdChain Guardian explores a software-based approach that combines:

- Sensor-based anomaly detection.
- Machine-learning-based predictive monitoring.
- Environmental and weather context.
- Road-network route estimates.
- Context-aware risk assessment.
- Multi-agent recovery planning.
- Human-supervised execution and verification.

The project uses a simulated logistics network and real external context data to investigate how these components can work together.

## 1.1 Problem statement

Cold-chain operations can experience temperature excursions and operational disruptions that require timely identification and coordinated recovery decisions.

A monitoring system that considers only current sensor readings may overlook environmental conditions and route-related factors that influence operational risk.

The problem addressed by this project is the development of an integrated decision-support system that combines sensor information, predictive models, environmental context and recovery planning to improve cold-chain monitoring and operational decision-making.

## 1.2 Research questions

The project investigates two related research questions:

1. Can machine-learning models identify abnormal cold-chain telemetry and provide early warnings of future risk-level transitions?
2. Does incorporating real-world weather and routing context improve cold-chain risk assessment and recovery decisions compared with a simulation using fixed environmental conditions?

The second question motivates the Level 2 experiments involving Bengaluru weather and routing integration. The implementation establishes the integration capability, while a controlled comparative experiment is still required to establish whether the context improves decision quality.

## 1.3 Objectives

1. Develop a simulated cold-chain logistics environment.
2. Generate and analyse cold-chain telemetry.
3. Train and evaluate machine-learning models for anomaly detection.
4. Investigate early warning using real transportation sensor observations.
5. Integrate external weather forecast information.
6. Integrate road-network routing estimates.
7. Develop context-aware risk assessment.
8. Implement multi-agent recovery planning.
9. Integrate backend APIs with an interactive dashboard.
10. Evaluate system functionality and document limitations.

---

# 2. System Overview

ColdChain Guardian is implemented as a software simulation and decision-support platform.

The original simulation environment contains:

- 2 warehouses.
- 3 refrigerated trucks.
- 5 delivery locations.
- 6 simulated batches.

The Level 2 geographical scenario uses representative Bengaluru locations. The logistics facilities and delivery locations are simulated entities rather than verified operational facilities.

## 2.1 Major system components

### Simulation engine

The simulation environment models cold-chain transportation, warehouse conditions, truck telemetry, batch exposure and operational events.

SimPy is used to model time-dependent processes.

### Machine-learning module

Machine-learning models analyse telemetry and identify abnormal conditions. The research also investigates future risk-level transitions using a separate real transportation dataset.

### Context integration module

External environmental and routing information is integrated into the system.

- Open-Meteo provides weather forecast information.
- OSRM provides road-network route estimates.
- OpenStreetMap provides the underlying road-network data.

### Multi-agent decision-support module

Specialised agents perform monitoring, risk assessment, inventory prioritisation, recovery planning and execution verification.

### Backend API

FastAPI exposes simulation, telemetry, fleet, warehouse, batch, workflow and context-related endpoints.

### Frontend dashboard

The React frontend provides an interface for viewing operational information and interacting with the context intelligence and risk assessment functionality.

---

# 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Simulation | SimPy |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn |
| Network modelling | NetworkX |
| Route optimisation | OR-Tools |
| Context-aware agent workflow | LangGraph |
| Backend | FastAPI |
| API server | Uvicorn |
| Frontend | React |
| Build tool | Vite |
| Visualisation | Recharts |
| Map visualisation | Leaflet |
| Weather source | Open-Meteo |
| Routing engine | OSRM |
| Road-network data | OpenStreetMap |
| Testing | Pytest |
| Version control | Git and GitHub |

---

# 4. System Architecture

The system follows a modular architecture in which the simulation, machine-learning models, agents, external integrations, backend and frontend operate as separate components.

## 4.1 Architecture flow

1. The simulation generates warehouse, truck and batch telemetry.
2. The monitoring component receives operational readings.
3. The machine-learning model evaluates abnormal telemetry patterns.
4. The risk assessment agent calculates sensor-based risk.
5. The context integration service retrieves weather forecast and route information.
6. The context-aware risk agent evaluates additional operational context.
7. The recovery planning agent evaluates available recovery resources.
8. The execution and verification component simulates approved actions.
9. FastAPI exposes the results through API endpoints.
10. The React dashboard presents the operational information.

## 4.2 Multi-agent architecture

### Monitoring Agent

Responsible for monitoring simulated sensor readings and operational conditions.

### Temperature Risk Assessment Agent

Evaluates sensor-related conditions, including temperature, excursion duration, cumulative exposure, temperature rate, anomaly probability, cooling status and door status.

### Context-Aware Risk Assessment Agent

Combines the sensor assessment with weather and route context. It produces a separate operational context score and associated reasons.

### Inventory Prioritisation Agent

Prioritises inventory based on operational risk and recovery requirements.

### Recovery Planning Agent

Evaluates recovery resources based on risk reduction, deadline feasibility, capacity compatibility and operational cost.

### Execution and Verification Agent

Simulates the execution and verification of recovery actions. Operator approval is required before execution is treated as authorised.

### Supervisor / Workflow Coordination

Coordinates agent outputs and workflow decisions. Human approval remains part of the operational decision process.

---

# 5. Simulation Environment

The simulation provides a controlled environment for evaluating cold-chain behaviour under different operational scenarios.

## 5.1 Simulated network

The network includes two cold-storage warehouses, three refrigerated trucks and five delivery locations.

For Level 2, the simulated locations are:

| ID | Simulated location | Locality |
|---|---|---|
| WH-01 | North-West Cold Store | Yeshwanthpur |
| WH-02 | East Cold Store | Whitefield |
| DL-01 | North Medical Centre | Hebbal |
| DL-02 | East Medical Centre | Indiranagar |
| DL-03 | South Medical Centre | Jayanagar |
| DL-04 | Central Medical Centre | Koramangala |
| DL-05 | South-East Medical Centre | Electronic City |

These are representative simulation points and should not be interpreted as verified facilities.

## 5.2 Synthetic scenario generation

The original simulation generated telemetry across six scenarios:

1. Normal operation.
2. Gradual temperature excursion.
3. Sudden temperature excursion.
4. Sensor anomaly.
5. Refrigeration failure.
6. Door-open event.

The synthetic dataset contained 1,440 rows in its initial scenario generation, with 240 observations per scenario.

Subsequent episode-based experiments used additional generated telemetry.

Synthetic data provides a controlled way to test system behaviour, but it does not replace validation using real pharmaceutical transportation data.

---

# 6. Machine-Learning-Based Anomaly Detection

## 6.1 Objective

The first machine-learning track investigates whether abnormal cold-chain telemetry can be identified using historical and derived sensor features.

The Day 9 experiment trained a Random Forest Classifier using synthetic telemetry.

## 6.2 Input features

The model used seven features:

- temperature_c
- ambient_temperature_c
- cooling_on
- door_open
- temperature_rate_c_per_min
- rolling_mean_3
- rolling_std_3

The target variable was `point_anomaly_label`.

## 6.3 Dataset split

The evaluation used an episode-based split to avoid placing observations from the same episode in both training and testing.

| Dataset | Rows | Episodes |
|---|---:|---:|
| Training | 5,760 | 48 |
| Testing | 1,440 | 12 |
| Episode overlap | 0 | 0 |

## 6.4 Model performance

The evaluated model was a Random Forest Classifier.

| Metric | Result |
|---|---:|
| Accuracy | 99.72% |
| Macro precision | 99.85% |
| Macro recall | 98.51% |
| Macro F1-score | 99.17% |
| Anomaly precision | 100.00% |
| Anomaly recall | 97.01% |
| Anomaly F1-score | 98.48% |

## 6.5 Confusion matrix

| Actual / Predicted | Normal | Anomaly |
|---|---:|---:|
| Normal | 1,306 | 0 |
| Anomaly | 4 | 130 |

The model correctly classified 1,306 normal observations and 130 anomaly observations. Four anomalous observations were classified as normal.

## 6.6 Interpretation

The model achieved high classification performance on the held-out synthetic episode test set.

The zero episode overlap provides separation between the training and test episodes. However, the result should be interpreted as performance on the generated simulation dataset, not as evidence of equivalent accuracy on real-world transportation or pharmaceutical data.

---

# 7. Real Transportation Dataset Research

A separate research track investigated early warning using a real strawberry cold-chain transportation dataset.

## 7.1 Dataset description

**Dataset:** Professor29/Cold-Chain-Transportation-Strawberry

| Attribute | Value |
|---|---:|
| Original processed observations | 14,398 |
| Shipments | S1–S6 |
| Sensor positions | 9 |
| Early-warning cohort | 2,523 |
| Positive observations | 214 |
| Negative observations | 2,309 |
| Positive prevalence | Approximately 8.48% |

The prediction target represents a future risk-level outcome. It is not independently verified physical product damage.

The dataset is not pharmaceutical-specific and is not specific to Bengaluru.

## 7.2 Experimental methodology

The research included:

- Dataset exploration and preprocessing.
- Leave-one-shipment-out baseline evaluation.
- Threshold optimisation.
- Advanced model comparison.
- Event-level evaluation.
- Warning-window robustness.
- Model explainability.
- Permutation feature importance.
- Shipment-level error analysis.
- Distribution shift analysis.
- Class-conditional feature analysis.
- Probability calibration.
- Nested calibration comparison.
- Calibrated decision analysis.
- Threshold sensitivity.
- Event-level threshold analysis.
- Alert burden analysis.
- Temporal validation.
- Temporal error analysis.
- Coverage-aware event evaluation.

## 7.3 Leave-one-shipment-out baseline comparison

| Model | Accuracy | Balanced accuracy | Macro F1 | Positive recall |
|---|---:|---:|---:|---:|
| Dummy | 91.52% | 50.00% | 0.4779 | 0.00% |
| Logistic Regression | 74.36% | 69.67% | 0.5703 | 64.02% |
| Random Forest | 87.20% | 62.90% | 0.6189 | 33.64% |

The Dummy baseline achieved high accuracy by favouring the majority class, demonstrating why accuracy alone is insufficient for an imbalanced dataset.

## 7.4 Temporal validation

A chronological 70/30 within-shipment split was used, with a 120-minute purge before each test period.

The model was trained using pooled earlier observations from all six shipments. This is a pooled temporal evaluation and not an unseen-shipment generalisation experiment.

### Temporal model comparison

| Metric | Dummy | Logistic Regression |
|---|---:|---:|
| Test observations | 760 | 760 |
| Accuracy | 85.92% | 87.76% |
| Balanced accuracy | 50.00% | 65.53% |
| Precision | 0.00% | 61.67% |
| Recall | 0.00% | 34.58% |
| F1-score | 0.00% | 44.31% |
| Average precision | 0.1408 | 0.5321 |

The Logistic Regression model improved balanced accuracy and average precision compared with the Dummy baseline.

However, its recall at the evaluated classification threshold remained limited.

## 7.5 Temporal error analysis

The Logistic Regression model produced:

| Result | Count |
|---|---:|
| True positives | 37 |
| True negatives | 630 |
| False positives | 23 |
| False negatives | 70 |

The model identified 37 positive observations but missed 70 positive observations.

This demonstrates that a model with relatively high overall accuracy may still fail to identify a substantial proportion of positive cases.

## 7.6 Event-level evaluation

The event-level experiments evaluated warning performance before reconstructed risk-level transitions.

The Day 6 Logistic Regression fixed-threshold experiment produced:

| Metric | Result |
|---|---:|
| Actual events | 21 |
| Detected events | 20 |
| Missed events | 1 |
| Event recall | 95.24% |
| Alert episodes | 50 |
| Matched alert episodes | 20 |
| False alert episodes | 22 |
| Redundant alert episodes | 8 |
| Mean lead time | 88 minutes |
| Median lead time | 115 minutes |

This result demonstrates why event-level evaluation provides additional information beyond row-level classification metrics.

The event recall should be interpreted alongside the number of false and redundant alerts.

## 7.7 Probability calibration

Calibration experiments compared the original model probabilities with Platt Scaling and Isotonic calibration.

| Method | Average precision | Brier score | Log loss | ECE |
|---|---:|---:|---:|---:|
| Original | 0.2991 | 0.1793 | 0.5837 | 0.2618 |
| Platt Scaling | 0.3088 | 0.0705 | 0.2573 | 0.0311 |
| Isotonic | 0.2257 | 0.0719 | 0.3004 | 0.0196 |

Platt Scaling improved the pooled Brier score, log loss and expected calibration error compared with the original probabilities.

Isotonic calibration achieved the lowest expected calibration error in this comparison, but its average precision was lower.

Calibration improves probability reliability; it does not automatically improve classification or event-detection performance.

## 7.8 Alert threshold and alert burden

The Day 17 experiments compared fixed and tuned thresholds.

All four Logistic Regression strategies detected 20 of 21 events.

| Strategy | Alert episodes | False alerts | Redundant alerts | Mean lead time |
|---|---:|---:|---:|---:|
| Original fixed 0.50 | 50 | 22 | 8 | 88 min |
| Original pooled 0.39 | 50 | 25 | 5 | 99 min |
| Original nested threshold | 55 | 30 | 5 | 99.5 min |
| Platt nested threshold | 52 | 27 | 5 | 99.5 min |

The results illustrate a trade-off between warning lead time and alert burden.

A threshold that increases warning lead time may also increase the number of false alerts.

---

# 8. Weather Integration

## 8.1 Objective

Weather conditions can provide additional environmental context for cold-chain transportation.

The project integrated Open-Meteo forecast information for Bengaluru.

## 8.2 Implementation

The weather integration module is:

`backend/integrations/weather_client.py`

The selected geographical coordinates are:

- Latitude: 12.9716
- Longitude: 77.5946
- Timezone: Asia/Kolkata

The retrieved forecast dataset contained 168 hourly records and 14 columns, with no missing values at the time of the recorded retrieval.

The forecast covered the period from 29 December 2026 to 4 January 2027.

## 8.3 Weather variables

The integration captures environmental information such as:

- Temperature.
- Apparent temperature.
- Relative humidity.
- Precipitation.
- Rain.
- Wind speed.
- Weather code.
- Cloud cover.

The original API response is preserved separately from the processed hourly CSV.

## 8.4 Weather limitations

The integrated information is forecast data, not verified historical observations or live product-temperature measurements.

Ambient weather conditions must not be interpreted as direct evidence of product damage or internal cargo temperature.

---

# 9. Routing Integration

## 9.1 Objective

Route distance and estimated travel duration can provide additional context for recovery planning and operational risk assessment.

## 9.2 Implementation

The routing module is:

`backend/integrations/routing_client.py`

The project uses OSRM with OpenStreetMap road-network data.

A test route between Vidhana Soudha and Kempegowda International Airport returned:

| Metric | Result |
|---|---:|
| Distance | 34.392 km |
| Estimated duration | 35.92 minutes |
| Route coordinates | 1,020 |

The route result is a routing-engine estimate. It is not a live traffic measurement.

## 9.3 Route planner

The route planner supports two modes:

1. Synthetic baseline route estimates.
2. OSRM road-network route estimates.

This allows comparison between fixed synthetic assumptions and externally derived road-network estimates.

The original synthetic route functionality remains available.

## 9.4 Routing limitations

The public OSRM demonstration server is not guaranteed to be continuously available and may impose usage restrictions.

The route estimates do not establish actual traffic conditions, delivery performance or verified travel times.

---

# 10. Context-Aware Risk Assessment

## 10.1 Objective

The context-aware risk agent extends sensor-based assessment by considering environmental and route-related information.

The implementation is:

`backend/agents/context_aware_risk_agent.py`

## 10.2 Sensor-based assessment

The existing temperature risk assessment agent evaluates:

- Temperature.
- Excursion duration.
- Cumulative exposure.
- Temperature rate.
- Anomaly probability.
- Cooling status.
- Door status.

It produces a sensor-based risk score and risk level.

## 10.3 Operational context assessment

The context-aware component evaluates information such as:

- High ambient temperature.
- Very high ambient temperature.
- High humidity.
- Precipitation.
- Long estimated route duration.
- Very long estimated route duration.

The experimental context configuration includes:

| Parameter | Threshold |
|---|---:|
| Hot weather | 30°C |
| Very hot weather | 35°C |
| High humidity | 80% |
| Precipitation | 2 mm |
| Long route | 30 minutes |
| Very long route | 60 minutes |

The context component produces a separate score with a maximum of 50.

## 10.4 Interpretation

Sensor risk and operational context risk are kept separate.

This distinction is important because environmental context does not independently establish that a product has experienced a temperature excursion.

The context score is experimental and has not been clinically, operationally or scientifically validated as a pharmaceutical risk measure.

---

# 11. Recovery Planning Experiments

## 11.1 Recovery planning

The recovery planning agent evaluates available resources and possible recovery actions.

The implementation considers:

- Risk reduction.
- Deadline feasibility.
- Capacity compatibility.
- Operational cost.
- Temperature compatibility.
- Availability.
- Route duration.
- Origin and destination.

The existing recovery planning weights are:

| Factor | Weight |
|---|---:|
| Risk reduction | 0.40 |
| Deadline feasibility | 0.25 |
| Capacity fit | 0.20 |
| Operational cost | 0.15 |

The agent ranks feasible recovery options but does not independently authorise real-world action.

## 11.2 Route comparison experiment

Day 26 compared synthetic route estimates with OSRM route estimates across ten warehouse-to-delivery route pairs.

The experiment used the same batch constraints and a 45-minute deadline.

### Results

| Metric | Synthetic baseline | OSRM |
|---|---:|---:|
| Mean travel time | 60.10 min | 22.30 min |
| Mean route distance | 27.10 km | 17.50 km |

Average differences:

- Travel time difference: -37.80 minutes.
- Distance difference: -9.60 km.

Five routes changed from infeasible to feasible under the 45-minute deadline when OSRM estimates were used.

Five routes changed their feasibility or availability status.

No different resource selections were observed because the experiment evaluated only one candidate resource, TR-01, for each route.

## 11.3 Interpretation

The results show that route estimation assumptions can materially influence recovery feasibility.

However, the experiment does not establish that OSRM estimates are more accurate than actual travel times. It demonstrates the effect of replacing synthetic route assumptions with road-network routing estimates.

A further controlled experiment is needed to quantify whether adding weather and routing context improves recovery decision quality.

---

# 12. Backend and API Integration

## 12.1 FastAPI backend

The backend exposes simulation, telemetry, workflow and context functionality.

The context service is implemented in:

`backend/api/context_service.py`

The FastAPI application is:

`backend/api/app.py`

## 12.2 Context API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/context/weather` | Retrieve selected Bengaluru weather forecast |
| GET | `/api/v1/context/route` | Estimate a route between network locations |
| POST | `/api/v1/context/assess` | Perform context-aware risk assessment |

## 12.3 Other API functionality

The backend also exposes endpoints for:

- Health checks.
- Simulation start and status.
- Fleet information.
- Warehouse information.
- Batch information.
- Truck telemetry.
- Warehouse telemetry.
- Incident information.
- Workflow creation and status.
- Workflow decisions.

## 12.4 API verification

The following endpoint groups were tested through the FastAPI Swagger interface:

- Health.
- Weather context.
- Route context.
- Context-aware risk assessment.
- Simulation.
- Simulation status.
- Fleet.
- Warehouses.
- Batches.
- Telemetry and incidents.
- Workflow operations.

The tested endpoints returned HTTP 200 responses during the recorded validation session.

---

# 13. Frontend Dashboard

The frontend is implemented using React and Vite.

The dashboard uses a light interface with a navy sidebar, teal accents and an off-white content background.

## 13.1 Dashboard modules

### Overview

Provides an operational summary of the simulated cold-chain network.

### Batches

Displays batch information and status.

### Fleet

Displays simulated truck and refrigeration information.

### Warehouses

Displays warehouse information and operational readings.

### AI Agents

Provides access to agent-related operational information.

### Approvals

Displays recovery workflow approval information and decisions.

### Context Intelligence

Provides:

- Weather forecast cards.
- Bengaluru simulated network map.
- Route estimate controls.
- Context-aware risk assessment.
- Separate sensor-risk and context-risk outputs.

## 13.2 Map representation

The map displays the representative simulated warehouses and delivery locations.

The pins should not be interpreted as verified medical centres, warehouses or operational facilities.

---

# 14. Testing and Validation

## 14.1 Automated testing

The project uses Pytest to test simulation, agents, integrations, APIs and research functionality.

The latest recorded full test suite result was:

**135 tests passed.**

## 14.2 Backend verification

The FastAPI application was launched and tested using the Swagger interface.

The health, context, simulation, fleet, warehouse, batch, telemetry, incident and workflow functionality was checked.

## 14.3 Frontend verification

The dashboard pages were opened and reviewed.

The Context Intelligence page was tested with weather information, route estimates and a risk assessment request.

A production frontend build had also completed successfully in the recorded development checks. A large JavaScript bundle warning was non-blocking.

## 14.4 Git and repository verification

The project was version-controlled using Git and maintained in GitHub.

The repository was checked for generated dependencies, build files and temporary database artefacts that should not be tracked.

The latest recorded Git status showed a clean working tree and an up-to-date main branch.

---

# 15. Research Findings and Discussion

The experiments provide several observations.

## 15.1 Synthetic anomaly detection

The Random Forest model achieved 99.72% accuracy and 99.17% macro F1 on the held-out synthetic episode test set.

This demonstrates that the model can identify generated anomaly patterns effectively within the controlled simulation environment.

## 15.2 Real transportation data

The strawberry dataset experiments demonstrate that model performance depends on the validation method and class distribution.

The temporal Logistic Regression model achieved 87.76% accuracy but only 34.58% recall at the evaluated threshold.

This highlights the importance of balanced accuracy, precision, recall, F1-score and event-level evaluation.

## 15.3 Event-based evaluation

The event-level experiments detected 20 of 21 reconstructed events for the Logistic Regression fixed-threshold strategy.

However, the strategy also generated false and redundant alert episodes.

Therefore, high event recall should not be considered independently of alert burden.

## 15.4 Calibration

Probability calibration improved several pooled probability reliability metrics.

However, better calibration did not automatically eliminate missed events or false alerts.

## 15.5 Route context

The route comparison showed that synthetic and road-network-based route estimates can produce different recovery feasibility outcomes.

Five of the ten tested routes changed from infeasible to feasible under the selected deadline.

## 15.6 Context-aware decision support

The integrated context agent provides a mechanism for separating sensor-based risk from environmental and route-related context.

This provides a foundation for future controlled experiments comparing fixed-environment and context-aware decision-making.

---

# 16. Limitations

The project has several important limitations.

1. The original simulation is software-based and does not control real trucks, refrigeration equipment or warehouse infrastructure.
2. Synthetic anomaly detection performance cannot be directly generalised to real-world pharmaceutical operations.
3. The strawberry dataset is not pharmaceutical-specific.
4. The strawberry dataset contains only six shipments.
5. Future risk-level transitions are not independently confirmed physical damage events.
6. The positive class is relatively small, creating class imbalance.
7. Temporal and leave-one-shipment-out validation evaluate different forms of generalisation.
8. The temporal model misses a substantial number of positive observations at the evaluated threshold.
9. Weather information is forecast data rather than verified historical or real-time cargo measurements.
10. OSRM route durations are estimates and do not represent live traffic.
11. The Bengaluru network uses representative simulated locations rather than verified facilities.
12. The context risk score is experimental and unvalidated.
13. The Day 26 route comparison does not establish actual travel-time accuracy.
14. A controlled comparative evaluation of fixed-environment and context-aware decisions remains necessary.
15. The system is not validated for pharmaceutical stability, regulatory compliance or autonomous product release decisions.

---

# 17. Future Work

The following improvements can extend the project:

1. Conduct controlled experiments comparing fixed and context-aware simulations.
2. Evaluate the effect of weather context on recovery feasibility and risk assessment.
3. Integrate historical weather observations for retrospective experiments.
4. Compare OSRM route estimates against observed travel times.
5. Investigate additional machine-learning models and temporal architectures.
6. Improve recall while controlling false-alert burden.
7. Evaluate model generalisation using more independent shipments.
8. Investigate additional real pharmaceutical cold-chain datasets.
9. Extend recovery planning to multiple competing resources.
10. Improve the reliability and resilience of external API integrations.
11. Introduce more extensive workflow and integration tests.
12. Evaluate the system using operationally validated temperature and exposure requirements.

---

# 18. Conclusion

ColdChain Guardian establishes a modular software-based foundation for intelligent cold-chain monitoring and decision support.

The project combines synthetic simulation, machine-learning anomaly detection, real transportation sensor research, external weather and routing integrations, context-aware risk assessment, recovery planning and a web-based dashboard.

The synthetic Random Forest experiment achieved 99.72% accuracy and 99.17% macro F1 on its held-out episode test set. The separate real strawberry transportation research demonstrated the importance of temporal validation, class imbalance, event-level evaluation, calibration and alert burden.

The Bengaluru integration demonstrated how external weather forecasts and road-network route estimates can be incorporated into a simulated logistics environment. The Day 26 comparison showed that route assumptions can influence recovery feasibility.

The project therefore demonstrates the feasibility of integrating machine-learning research and context-aware multi-agent decision support in a controlled software environment.

Further controlled experimentation and validation with relevant pharmaceutical transportation data are necessary before making claims about real-world pharmaceutical cold-chain performance.

---

# 19. References and Data Sources

1. Professor29, *Cold-Chain-Transportation-Strawberry*, Hugging Face dataset.
2. Open-Meteo, Weather Forecast API — https://open-meteo.com/
3. OSRM, Open Source Routing Machine — https://project-osrm.org/
4. OpenStreetMap contributors — https://www.openstreetmap.org/copyright
5. SimPy documentation — https://simpy.readthedocs.io/
6. Scikit-learn documentation — https://scikit-learn.org/stable/
7. FastAPI documentation — https://fastapi.tiangolo.com/
8. React documentation — https://react.dev/
9. NetworkX documentation — https://networkx.org/documentation/

---

**Project Repository:**  
https://github.com/vaishnaviperu/ColdChainGuardian

**End of Report**

