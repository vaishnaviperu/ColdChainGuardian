# ColdChain Guardian — Day 3 Update

## Apply
Extract this update ZIP into the existing `ColdChainGuardian` project directory, merging/replacing files.

## Run
```bash
source .venv/bin/activate
pip install -r requirements.txt
python -m backend.main
python -m pytest -q
```

## Added
- Inventory reservation and release
- Capacity-checked replenishment
- Capacity-checked inter-warehouse batch transfers
- Batch delivery deadlines and on-time/late event recording
- Periodic warehouse temperature readings
- Warehouse upper-temperature alarm events
- Inventory snapshot and warehouse capacity summary
- Tests for inventory operations and warehouse monitoring

## Assumptions and limits
- Route times, deadlines, warehouse temperature behaviour and product profiles are synthetic demo assumptions.
- This is not a validated pharmaceutical logistics or stability system.
- Temperature excursions are operational alerts for authorised assessment, not automated product release/discard decisions.
- Inter-warehouse transfers update the inventory ledger only; physical transfer vehicles and transfer transit time are future work.
