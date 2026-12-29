# Day 26 — Comparative Evaluation of Routing Approaches

## 1. Research objective

Compare synthetic routing estimates with OSRM-based OpenStreetMap road-network estimates in the Bengaluru simulated cold-chain logistics network.

## 2. Experimental setup

- Routes evaluated: 10
- Warehouses: 2
- Delivery locations: 5
- Routing approaches: Synthetic and OSRM
- Delivery deadline: 45 minutes
- Recovery candidate: TR-01
- Batch constraints and recovery weights held constant.

## 3. Travel-time comparison

- Mean synthetic travel time: 60.10 minutes
- Mean OSRM travel time: 22.30 minutes
- Mean difference (OSRM - synthetic): -37.80 minutes

## 4. Distance comparison

- Mean synthetic distance: 27.10 km
- Mean OSRM distance: 17.50 km
- Mean difference (OSRM - synthetic): -9.60 km

## 5. Recovery feasibility

- Routes with changed feasibility: 5
- Routes with changed selection availability: 5
- Routes selecting a different resource: 0

## 6. Route-level results

| Origin | Destination | Synthetic (min) | OSRM (min) | Synthetic feasible | OSRM feasible |
|---|---|---:|---:|---|---|
| WH-01 | DL-01 | 26 | 14 | True | True |
| WH-01 | DL-02 | 36 | 21 | True | True |
| WH-01 | DL-03 | 30 | 20 | True | True |
| WH-01 | DL-04 | 51 | 22 | False | True |
| WH-01 | DL-05 | 89 | 34 | False | True |
| WH-02 | DL-01 | 119 | 26 | False | True |
| WH-02 | DL-02 | 101 | 13 | False | True |
| WH-02 | DL-03 | 67 | 25 | False | True |
| WH-02 | DL-04 | 42 | 20 | True | True |
| WH-02 | DL-05 | 40 | 28 | True | True |

## 7. Interpretation

The OSRM-based routing estimates were shorter than the synthetic estimates for the evaluated route pairs. Five routes changed from infeasible to feasible under the 45-minute simulated delivery deadline.

This indicates that the choice of routing model can materially affect simulated recovery feasibility.

The experiment used one recovery candidate per route. Therefore, it evaluates recovery selection availability, not competition between multiple vehicles or resources.

## 8. Limitations

- OSRM durations are routing-engine estimates, not live traffic.
- Synthetic road-network values are predefined assumptions.
- The warehouse and delivery locations are representative simulated locations, not verified facilities.
- One recovery candidate was evaluated per route.
- The experiment does not validate real pharmaceutical delivery performance.
- No real shipment execution or product-stability assessment was performed.

## 9. Conclusion

In this simulated Bengaluru network, OSRM routing produced different route estimates and changed deadline feasibility for five of ten route pairs. These results demonstrate the potential operational impact of incorporating road-network context into recovery planning. Further evaluation with multiple recovery resources and independent traffic or travel-time observations is needed.

## 10. Reproducibility

Input: `day26_route_comparison.csv`

Output: `day26_research_report.md`
