# AutoGuard AI V2 — Backend API

FastAPI + SQLite + Supervised ML backend for automotive diesel engine fault prediction, predictive maintenance, multi-horizon sensor forecasting, and Digital Twin telemetry.

## Run Server

```powershell
python backend/run_server.py --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## Core API Endpoints

- `GET /api/v1/health` — Backend readiness, loaded ML models, SQLite counts.
- `GET /api/v1/models/metrics` — Untouched test metrics for binary, multiclass, and forecasting v2 models + RUL capability status.
- `GET /api/v1/sensors/schema` — Required `17` engine signals, optional `ExPrs` alias, input modes, and explicitly marked unsupported UI parameters (`CHT`, `FuelFlow`, `OilTemp`, `OilPrs`, `Vibration`, `BatteryVoltage`, `AlternatorCurrent`).
- `GET /api/v1/sensors/capabilities` — Per-sensor diagnosability catalog (`10` reliable primary signals, `5` contextual secondary signals, `2` operating-point inputs, `7` unsupported UI channels).
- `POST /api/v1/sensors/diagnose` — Full or partial sensor-level predictive maintenance (explicit `"Not Provided"` handling and Healthy operating-point baseline checks when peer signals are omitted).
- `GET /api/v1/sensors/presets` — Real 25-step sequences from the untouched chronological test split across all 10 classes.
- `POST /api/v1/engines` / `GET /api/v1/engines` / `GET /api/v1/engines/{engine_id}` — Register and inspect monitored engines.
- `POST /api/v1/predict` — Single-row (with optional SQLite historical causal context) or sequence prediction returning binary condition, multiclass fault category, full 10-class probability distribution, top physics residuals, predictive-maintenance actions & priority, optional forecast, and RUL status.
- `GET /api/v1/predictions/history` & `GET /api/v1/predictions/{prediction_id}` — Query saved prediction history.
- `POST /api/v1/monitoring/ingest` & `GET /api/v1/monitoring/{engine_id}/stream` — Stream sensor batches and inspect telemetry.
- `GET /api/v1/digital-twin/{engine_id}` — Real-time Digital Twin subsystem stress & health scores (`egr_subsystem`, `intake_maf_subsystem`, `boost_map_subsystem`, `exhaust_subsystem`).
- `GET /api/v1/maintenance` & `PATCH /api/v1/maintenance/{record_id}` — Track maintenance alerts and update service status (`Open`, `In Progress`, `Resolved`, `Dismissed`).
- `GET /api/v1/forecast/requirements` & `POST /api/v1/forecast` — Supervised `+1/+3/+5/+10` step multi-sensor forecasting with projected fault risk (`>= 5` steps required, `10+` recommended).
- `GET /api/v1/rul` & `POST /api/v1/rul` — Honest `supported=false` RUL capability report (no synthetic RUL values).
- `GET /api/v1/analytics/summary` & `GET /api/v1/analytics/report/{engine_id}` — Fleet analytics and engine diagnostic reports.

