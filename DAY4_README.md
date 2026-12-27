# ColdChain Guardian — Day 4 Update

## Apply
Extract this update ZIP into your existing `ColdChainGuardian` project directory, merging/replacing files.

## Run
```bash
source .venv/bin/activate
python -m backend.main
python -m pytest -q
```

## New Day 4 features
- Time-varying synthetic ambient temperature
- Door-open thermal load during truck unloading
- Warehouse and truck thermal updates use the same configurable thermal model
- Warehouse refrigeration failure and restoration scenario
- Batch-level cumulative temperature exposure (degree-minutes outside configured range)
- Batch excursion duration and observed min/max temperature tracking
- New `batch_exposure_readings.csv`

## Interpretation and limitations
The model is an illustrative synthetic first-order approximation, not a calibrated thermal model or pharmaceutical stability model. Ambient cycle, noise, cooling rates, door heat, warehouse response, and product profiles are simulation parameters. Exposure is an operational simulation indicator only; it does not estimate potency, shelf life, or product disposition. Any real product limits must come from authorised product-specific specifications, and excursions require authorised assessment.
