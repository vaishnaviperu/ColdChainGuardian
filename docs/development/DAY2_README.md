# ColdChain Guardian — Day 2 Update

## Apply this update
Extract this ZIP into your existing `ColdChainGuardian` repository and allow it to merge/replace files. It adds `backend/optimization/` and `backend/simulation/cargo_manager.py`, and updates the existing simulation files.

## Install the new dependency
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
python -m backend.main
```

## Test
```bash
python -m pytest -q
```

## New Day 2 capabilities
- NetworkX road graph with synthetic edge distances and travel times
- Shortest travel-time route planning
- Warehouse stock and capacity accounting
- Truck cargo manifests and remaining capacity
- Product/truck temperature-band compatibility validation
- Delivery status updates when a truck reaches its destination
- Tests for routing, loading, temperature compatibility and warehouse capacity

All route distances, speeds and temperature profiles are illustrative simulation assumptions, not live routing data or pharmaceutical handling advice. Product limits must be configured from authorised product-specific specifications before any real-world use.
