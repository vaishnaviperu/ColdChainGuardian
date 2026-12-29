# Day 21 API quick reference

Start the simulation:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/simulation/start
```

Read simulation status:

```bash
curl http://127.0.0.1:8000/api/v1/simulation/status
```

Read fleet:

```bash
curl http://127.0.0.1:8000/api/v1/fleet
```

Read warehouses and batches:

```bash
curl http://127.0.0.1:8000/api/v1/warehouses
curl http://127.0.0.1:8000/api/v1/batches
```

Read telemetry and incidents:

```bash
curl "http://127.0.0.1:8000/api/v1/telemetry/trucks?limit=5000"
curl "http://127.0.0.1:8000/api/v1/telemetry/warehouses?limit=5000"
curl http://127.0.0.1:8000/api/v1/incidents
```
