# AutoGuard AI — Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting

[![FastAPI](https://img.shields.io/badge/FastAPI-0.116.1-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.1.0-61DAFB.svg?style=flat&logo=react)](https://react.dev)
[![Three.js](https://img.shields.io/badge/Three.js-0.187.0-black.svg?style=flat&logo=three.js)](https://threejs.org)
[![Python](https://img.shields.io/badge/Python-3.10.14-3776AB.svg?style=flat&logo=python)](https://python.org)
[![PostgreSQL](https://img.shields.io/badge/Neon-PostgreSQL-336791.svg?style=flat&logo=postgresql)](https://neon.tech)
[![SQLite](https://img.shields.io/badge/SQLite-Local%20Fallback-003B57.svg?style=flat&logo=sqlite)](https://sqlite.org)
[![Deploy](https://img.shields.io/badge/Render-deploy%2Foriginal--fullstack-46E3B7.svg?style=flat&logo=render)](https://autoguard-ai-frontend-h74t.onrender.com/)

**AutoGuard AI** is a full-stack predictive maintenance, multi-horizon sensor forecasting, and 3D Digital Twin condition-monitoring platform for two-stage turbocharged common-rail automotive diesel engines. It combines supervised **Multilayer Perceptron (MLP)** fault classification, **Healthy-only Ridge physics residuals**, **direct multi-output Ridge sensor forecasting** (`+1`, `+3`, `+5`, `+10` steps), closed-loop maintenance verification, fleet telemetry analytics, and an interactive **Three.js WebGL 3D Digital Twin** backed by **FastAPI** and **Neon Serverless PostgreSQL** (with local **SQLite 3** fallback).

- **Live Web Application (Render):** https://autoguard-ai-frontend-h74t.onrender.com/
- **Live Backend API (Render):** https://autoguard-ai-backend-h74t.onrender.com/api/v1/health
- **Active Deployment Branch:** `deploy/original-fullstack`

---

## 1. Core Architecture & Features

### 1.1 Supervised ML Classification & Diagnostics (`V2`)
- **17 Continuous Telemetry Signals:** Evaluates intake, turbocharging, exhaust gas recirculation (EGR), and exhaust gas dynamics (`TempEGR`, `HPCInPrs`, `EngRPM`, `CACOutTemp`, `MAF`, `EngTq`, `O2concEx`, `TempCoEGR`, `ExTemp`, `InThrPos`, `NOxconcEx`, `PrsEGR`, `HPCOutTemp`, `InTemp`, `LPTOutTemp`, `MAP`, `EGR_position_desired`). Redundant `ExPrs` (verified identical to `PrsEGR` across all `1,572,243` rows) is accepted as an optional API alias and dropped before inference.
- **Binary Condition Screening (`MLPClassifier (128, 64)`, threshold $\tau = 0.45$):** Screens `Healthy` vs. `Faulty` operation on `166` engineered features, achieving **89.24% accuracy**, **92.54% balanced accuracy**, **99.56% fault precision**, **86.33% fault recall**, **92.47% F1-score**, **0.9426 ROC-AUC**, and **0.9842 PR-AUC** on the untouched chronological test split.
- **10-Class Fault Isolation (`MLPClassifier (192, 96)`, Softmax argmax):** Achieves **77.60% test accuracy**, **74.08% balanced accuracy**, **86.39% macro precision**, and **78.03% macro F1-score** isolating:
  - `Healthy`
  - `EGVClog_10`, `EGVClog_20`, `EGVClog_30` (EGR valve restriction)
  - `MAFLowDrift_70`, `MAFLowDrift_80`, `MAFLowDrift_90` (Mass Air Flow sensor low drift)
  - `MAPLowDrift_70`, `MAPLowDrift_80`, `MAPLowDrift_90` (Manifold Absolute Pressure sensor low drift)
- **Composite State Resolution:** Explicitly flags `Conflicting Evidence (Inspection Required)` when supervised binary ML predicts Healthy ($p < 0.45$) while Healthy-baseline physics residuals detect abnormal subsystem deviations (`> p99`), as well as binary vs. multiclass model disagreements.

### 1.2 Dual Input-Mode Diagnostic Parity
- **Actual Physical Measurements Mode (`physical_measurement`):** Accepts real engineering units (`RPM`, `Nm`, `g/s`, `kPa`, `°C`, `%`, `ppm`), runs range plausibility validation (`PHYSICAL_UNITS_CATALOG`), standardizes 16 continuous signals via calibrated diesel baseline parameters (`(x - mean) / std`), and clips `EGR_position_desired` 1:1 within `[0.0, 75.0%]`.
- **Standardized Z-Score Mode (`standardized_zscore`):** Accepts model-native dimensionless features ($\mu \approx 0, \sigma \approx 1$) with `EGR_position_desired` in `[0.0, 75.0%]`, guarded in the UI against accidental physical-unit magnitudes.
- **Verified Mode Isolation & Parity:** Matched physical and Z-score inputs yield matching diagnostic labels, probabilities, and residual norms; incompatible scaling modes are strictly rejected across forecasting and verification workflows.

### 1.3 Direct Multi-Output Ridge Forecasting (`+1`, `+3`, `+5`, `+10` Steps)
- **Model Design:** Four horizon-specific **direct multi-output `Ridge` regression** models (`alpha = 10.0` selected via validation grid search over `10.0, 100.0, 500.0`) predicting all 17 telemetry channels simultaneously at **`+1`, `+3`, `+5`, and `+10` time steps ahead** (without recursive/autoregressive feedback chaining).
- **Strict 5-Reading Window:** Online forecasting enforces selection of the latest **5 consecutive readings** in the matching scaling mode from stored engine history (or an explicit sequence $\ge 5$ rows), rejecting shorter sequences with HTTP `422`.
- **Physical Safeguards & Inverse Calibration:** Forecasted Z-scores are converted back to physical engineering units (`x = z * std + mean`) with zero silent numerical clamping (`EGR_position_desired` stays clipped to `[0.0, 75.0%]`). Values exceeding physical bounds are flagged with `OOR` badges and horizon-uncertainty advisories.
- **Honest Post-Hoc Verification:** Forecasts remain `Awaiting Verification` until subsequent true readings arrive on the same engine in a compatible input mode.

### 1.4 Interactive 3D Diesel Engine Digital Twin (Section 8)
- Located as the dedicated interactive section inside the **Digital Twin & Stream** tab (`frontend/src/components/Engine3DView.jsx`).
- Procedural WebGL Three.js (`0.187.0`) representation of an **Inline-4 Turbocharged Common-Rail Automotive Diesel Engine** across **11 identifiable sub-assemblies**:
  1. Engine Block, Crankcase & Sump (`EngRPM`, `EngTq`)
  2. Cylinder Head & DOHC Valve Cover (`InTemp`, `ExTemp`)
  3. Common Rail Fuel Injection System (`EngTq`, `EngRPM`)
  4. Air Intake Duct, MAF Sensor & Electronic Throttle Body (`MAF`, `InThrPos`, `InTemp`)
  5. Intake Manifold & Boost Plenum (`MAP`, `InTemp`)
  6. Turbocharger Unit (`HPCInPrs`, `HPCOutTemp`, `LPTOutTemp`, `MAP`)
  7. Charge-Air Cooler / Intercooler (`CACOutTemp`, `HPCOutTemp`)
  8. High-Pressure EGR Valve Assembly (`EGR_position_desired`, `PrsEGR`, `TempEGR`)
  9. EGR Cooler Heat Exchanger (`TempEGR`, `TempCoEGR`, `PrsEGR`)
  10. Exhaust Manifold & Downpipe (`ExTemp`, `PrsEGR`)
  11. Exhaust Aftertreatment (DPF/SCR) & Sensor Probes (`O2concEx`, `NOxconcEx`, `LPTOutTemp`)
- **Interactive Controls:** Orbit rotation, zoom, `Reset View`, continuous turntable toggle, **Exploded Assembly View**, and raycast click-to-inspect.
- **Metallic Graphite Shading & Cyan Selection:** All 11 assemblies render in consistent metallic graphite grey/silver (`#69717d`–`#828b98`). Selecting an assembly highlights ONLY that component in **Cyan (`#22d3ee`)** with a Three.js `BoxHelper` wireframe outline while health status (`Green = Normal`, `Amber = Needs Attention`, `Red = Abnormal / Suspected Fault`, `Grey = Unmetered / Insufficient Evidence`) is displayed through the inspection panel and component badges.
- **7 Unmetered Channels Disclaimer:** Explicitly flags `OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, and `AlternatorCurrent` as `"Sensor Data Unavailable."` and never fabricates telemetry.
- **Robust WebGL Fallback:** Automatically falls back to a structured 2D component telemetry inspector when WebGL is unavailable.

### 1.5 Closed-Loop Maintenance Lifecycle & Operational Guardrails
- **Work-Order Automation:** Automatically opens or updates maintenance work orders when faulty conditions are detected (`Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved` / `Dismissed`).
- **Mandatory Post-Maintenance Retest Gate (`POST /api/v1/maintenance/{id}/verify`):** Submitting faulty post-repair telemetry blocks ticket closure and keeps the work order active until fresh healthy telemetry confirms restoration (`fault_probability < 0.45`).
- **Fleet Classification & Limits:** Supports `All Fleet`, `Operational`, `Test`, and `Archived` filters; enforces a **15-engine active operational cap** (with FIFO archival option) and a **20-test-run allowance per registered engine** (`reading_count` cap) to protect cloud tier resources.
- **Telemetry Quarantine:** Corrupt or mixed-scale historical records (such as contaminated Reading `#451`, quarantined in `DatabaseManager.init_db()`) are isolated from operational analytics, recent-history inference windows, and prediction counts.
- **Engine Management:** Supports non-destructive `Archive` / `Reactivate` locking as well as guarded permanent deletion requiring exact `engine_id` confirmation and audit logging to `engine_deletion_audit`.

---

## 2. Offline ML Training, Feature Engineering & Benchmarking Pipelines (`src/`)

All offline data preparation, feature engineering, model comparison, and training scripts live in `src/` and export frozen `.joblib` pipelines to `models/` (which the FastAPI backend loads at startup—no training runs in production serving).

```text
Raw Dataset (1,572,243 rows, 15 driving cycles, 33 recordings)
  │
  ▼ [src/preprocessing/clean_data_v2.py]
  ├─ Validates numeric dtypes & zero NaNs; drops exact duplicate ExPrs -> 17 signals
  ├─ Cleans <1e-6 float32 noise in EGR_position_desired
  └─ Intra-recording chronological 80:20 split -> 1,257,768 train / 314,475 untouched test
  │
  ├──► CLASSIFICATION PIPELINE [src/preprocessing/ + src/classification/]
  │     ├─ feature_engineering_v2.py -> 102 causal dynamic features:
  │     │    17 base + 17 backward diffs + 68 rolling mean/std (w=5, w=10)
  │     │    (grouped strictly by (recording_id, split) to block boundary leakage)
  │     ├─ physics_residuals_v2.py (PhysicsResidualTransformer) -> 64 residuals:
  │     │    Fits Ridge (alpha=10.0) strictly on Healthy training rows:
  │     │    • 15 operating-point residuals (deg-2 poly of EngRPM, EngTq + diffs)
  │     │    • 15 leave-one-out cross-sensor residuals + 2 L2 norms
  │     │    • Instantaneous (32) + roll_mean_10 smoothed (32) = 64 features
  │     ├─ Combined Feature Vector: 102 + 64 = 166 features
  │     ├─ validate_experiments_v2.py: 6-model benchmark across 5 feature views
  │     └─ train_and_evaluate_v2.py:
  │          • Binary MLP (128, 64), ReLU, Adam (lr=0.001, batch=2048, alpha=1e-3)
  │            trained on 589,680 balanced rows; threshold tau=0.45 tuned on inner val
  │          • Multiclass MLP (192, 96), ReLU, 10-class Softmax on all 1,257,768 rows
  │
  └──► FORECASTING PIPELINE [src/forecasting/]
        ├─ forecaster_v2.py -> 170 causal features (17 signals × 10):
        │    current (t), lags (t-1, t-2, t-4, t-9), diff, roll_mean/std (5 & 10)
        └─ train_forecaster_v2.py -> 4 direct multi-output Ridge models (alpha=10.0)
             predicting 17 channels at horizons +1, +3, +5, +10 steps
```

> **Note on Training vs. Online Serving Context:** Offline training builds forecasting lags up to `t-9` using full recording segments, whereas the online API enforces a strict 5-reading history buffer (`history_limit = 5`) and applies boundary backfill for earlier lags during serving.

---

## 3. Offline ML Evaluation & Benchmark Results vs. Live Cloud Verification

### 3.1 Offline Benchmark Results (Untouched Chronological Splits)

#### Multi-Model Feature & Algorithm Comparison (`src/classification/validate_experiments_v2.py`)
Evaluated on `combined166` (`166` features) under strict **chronological inner validation** (`0–60%` inner train $\rightarrow$ `60–80%` inner validation per recording, leaving the `20%` test set untouched):
- **Binary Task (6 model families benchmarked):** `LogisticRegression`, `MLP(64,32)`, `ExtraTrees`, `HistGradientBoosting`, `XGBoost`, and `CatBoost`.
  - Validation F1 / ROC-AUC highlights (`combined166`): `MLP` (`93.62%` F1 / `0.9653` AUC), `HistGradientBoosting` (`92.51%` F1 / `0.9609` AUC), `XGBoost` (`92.04%` F1 / `0.9563` AUC), `CatBoost` (`91.44%` F1 / `0.9513` AUC), `LogisticRegression` (`88.87%` F1 / `0.9332` AUC), `ExtraTrees` (`88.68%` F1 / `0.9387` AUC).
- **Multiclass Task (5 model families benchmarked):** `MLP(128,64)` (`90.26%` val acc, `90.90%` macro F1), `HistGradientBoosting` (`87.86%` val acc, `89.45%` macro F1), `XGBoost` (`85.38%` val acc, `87.64%` macro F1), `ExtraTrees` (`82.31%` val acc, `84.62%` macro F1), `LogisticRegression` (`79.87%` val acc, `82.79%` macro F1).

#### Final Untouched Test Set Results (`314,475` Chronological Test Samples)
- **Binary MLP V2 `(128, 64)` at $\tau = 0.45$:** `89.24%` Accuracy, `92.54%` Balanced Accuracy, `99.56%` Fault Precision, `86.33%` Fault Recall, `92.47%` Fault F1, `0.9426` ROC-AUC, `0.9842` PR-AUC (`TN=72,798`, `FP=927`, `FN=32,903`, `TP=207,847`).
- **Multiclass MLP V2 `(192, 96)`:** `77.60%` Accuracy, `74.08%` Balanced Accuracy, `86.39%` Macro Precision, `74.08%` Macro Recall, `78.03%` Macro F1.
- **2-Fold Cross-Driving-Cycle Generalization (`Cycle_RDE_Eifel` $\leftrightarrow$ `Cycle_RDE_Eifel2`):**
  - `Eifel → Eifel2`: Binary `92.81%` Acc (`92.99%` Balanced Acc), Multiclass `91.57%` Acc (`92.19%` Macro F1).
  - `Eifel2 → Eifel`: Binary `92.59%` Acc (`92.94%` Balanced Acc), Multiclass `90.79%` Acc (`91.42%` Macro F1).

#### Direct Multi-Output Ridge Forecasting Results (`artifacts/sensor_forecasting_metrics_v2.json`)
| Horizon | Selected `alpha` | Inner Val Mean $R^2$ | Test Mean $R^2$ | Test Min Sensor $R^2$ | Test Mean MAE | Test Mean RMSE | Evaluated Test Rows |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`+1` step** | `10.0` | `0.9893` | **`0.9808`** | `0.9247` | `0.1812` | `0.3922` | `314,145` |
| **`+3` steps** | `10.0` | `0.9582` | **`0.9486`** | `0.8065` | `0.4438` | `0.6464` | `314,079` |
| **`+5` steps** | `10.0` | `0.9206` | **`0.9042`** | `0.5848` | `0.6938` | `0.9444` | `314,013` |
| **`+10` steps** | `10.0` | `0.8209` | **`0.7935`** | `0.1029` | `1.0927` | `1.4319` | `313,848` |

### 3.2 Live Cloud Deployment & Browser Verification
Separately from the offline dataset benchmarks above, the live **Render + Neon PostgreSQL** deployment was verified via API integration suites, PostgreSQL migration integrity checks (`verify_neon_post_migration.py`), and headless Playwright browser tests covering Z-score and Physical diagnostic/forecasting parity (`+1, +3, +5, +10`), 5-reading history enforcement, HTTP `429` retry handling, and WebGL 3D Digital Twin rendering. *(Detailed logs live in `docs/final_reports/` and `docs/acceptance_tests/`.)*

---

## 4. Technology Stack, Cloud Deployment & Database Persistence

- **Backend:** Python `3.10.14`, FastAPI `0.116.1`, Uvicorn `0.35.0`, Pydantic `2.11.7` (`backend/main.py`, `backend/schemas.py`).
- **Machine Learning:** Scikit-learn `1.7.2` (`MLPClassifier`, `Ridge`), Joblib `1.5.3`, NumPy `2.2.6`, Pandas `2.3.3`, PyArrow `23.0.1`.
- **Database (`backend/database.py` & `src/database/`):**
  - **Production:** **Neon Serverless PostgreSQL** (`psycopg2-binary==2.9.10`, `ThreadedConnectionPool(minconn=1, maxconn=25)`), configured via `DATABASE_URL` environment variable with automatic `?` $\rightarrow$ `%s` SQL parameter adaptation.
  - **Local Fallback:** **SQLite 3** (`data/autoguard_v2.db`, `PRAGMA foreign_keys = ON`) automatically used when `DATABASE_URL` is unset.
  - **Migration & Verification Utilities:** `src/database/migrate_sqlite_to_postgres.py` and `src/database/verify_neon_post_migration.py` (strictly read-only parity audit).
- **Frontend:** React `19.1.0`, Vite `^6.3.5`, Three.js `^0.187.0`, Lucide React `^0.511.0`, with exponential HTTP `429` / cold-start retry logic in `frontend/src/api/client.js`.
- **Secondary Streamlit Interface (`streamlit_app/`):** Python Streamlit UI sharing the same frozen V2 models (`streamlit_app/app.py` and `streamlit_app/components/`).
- **Render Blueprint (`render.yaml`):**
  - **Backend Web Service:** `autoguard-ai-backend` (`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, health check `/api/v1/health`).
  - **Frontend Static Site:** `autoguard-ai-frontend` (`npm install && npm run build`, publishes `frontend/dist`, SPA rewrite `/* -> /index.html`, `VITE_API_BASE` linked from backend URL).
- **Testing & QA:** Pytest `9.2.0` (`74` tests collected across `10` files in `tests/`), Vitest `^3.2.7` (`13` tests across `App.test.jsx` and `Engine3DView.test.jsx`), Playwright Core `^1.65.0`.

---

## 5. FastAPI REST Endpoints Summary (`backend/main.py`)

| Category | Endpoints | Purpose |
| :--- | :--- | :--- |
| **System & Models** | `GET /api/v1/health`, `GET /api/v1/models/metrics` | Service health, loaded model status, benchmark metrics |
| **Sensors** | `GET /api/v1/sensors/{schema,units,capabilities,presets}`, `POST /api/v1/sensors/diagnose` | 17-signal metadata, calibration specs, partial sensor diagnostics |
| **Engines** | `GET/POST /api/v1/engines`, `GET/PATCH/DELETE /api/v1/engines/{engine_id}`, `POST .../archive`, `POST .../reactivate` | Fleet CRUD, FIFO archival, guarded permanent deletion |
| **Prediction** | `POST /api/v1/predict`, `GET /api/v1/predictions/history`, `GET /api/v1/predictions/{id}` | Dual-mode inference, 20-test cap check, diagnostic history |
| **Monitoring & Twin** | `POST /api/v1/monitoring/ingest`, `GET /api/v1/monitoring/{id}/stream`, `DELETE .../readings`, `GET /api/v1/digital-twin/{id}` | Telemetry batch ingestion, stream retrieval, 3D Digital Twin state |
| **Maintenance** | `GET /api/v1/maintenance`, `PATCH /api/v1/maintenance/{id}`, `POST /api/v1/maintenance/{id}/verify` | Ticket workflow and mandatory post-repair retest gate |
| **Forecasting** | `GET /api/v1/forecast/requirements`, `POST /api/v1/forecast`, `GET /api/v1/forecast/history`, `GET /api/v1/forecast/{id}/verifications`, `DELETE .../forecast/{id}` | 5-reading direct Ridge forecast (`+1/+3/+5/+10`) & verification |
| **RUL & Analytics** | `GET/POST /api/v1/rul`, `GET /api/v1/analytics/summary`, `GET /api/v1/analytics/report/{id}` | Honest RUL boundary disclosure, fleet KPIs, exportable JSON report |

---

## 6. Installation & Local Quickstart

### Prerequisites
- Python `3.10+`
- Node.js `18+` and `npm`

### Backend Setup (Local SQLite Fallback or `DATABASE_URL` for PostgreSQL)
```bash
# Clone and enter the repository root
git clone https://github.com/Palak117/Diesel-Engine-Fault-Prediction.git
cd Diesel-Engine-Fault-Prediction

# Install backend Python dependencies
pip install -r backend/requirements.txt

# Start the FastAPI backend server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Backend API Base:** `http://127.0.0.1:8000`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Health Check Endpoint:** `http://127.0.0.1:8000/api/v1/health`

### Frontend Setup
```bash
# From the repository root, enter the frontend directory
cd frontend

# Install dependencies (including Three.js)
npm install

# Start the Vite development server
npm run dev
```
- **Web Application URL:** `http://localhost:5173` *(or `http://127.0.0.1:5173`)*

### Optional Streamlit Interface
```bash
# From the repository root
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py
```

---

## 7. Test Suite Commands

### Backend Pytest Suite (`74` Collected Tests Across `10` Files)
```bash
# From the repository root
python -m pytest tests/ -v
```

### Frontend Vitest Suite (`13` Tests Across `2` Files) & Production Build
```bash
# From the repository root
cd frontend
npm test -- --run
npm run build
```

---

## 8. Frozen ML Artifact Cryptographic Hashes (SHA-256)

All 9 frozen ML pipelines and benchmark artifacts are verified bit-for-bit:

| Artifact Path | SHA-256 Hash |
| :--- | :--- |
| `models/fault_classification/autoguard_best_classifier_v2.joblib` | `1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374` |
| `models/fault_classification/autoguard_binary_classifier_v2.joblib` | `5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c` |
| `models/fault_classification/fault_label_encoder_v2.joblib` | `62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d` |
| `models/forecasting/sensor_forecaster_v2.joblib` | `dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e` |
| `artifacts/sample_sequences_v2.json` | `e7c0bd630ec1f27131f56ad4ee185a8784918c7335e9aebf8a9248d1ea26c376` |
| `artifacts/binary_fault_report_v2.json` | `68a9f5c18ab7cef01e9eb20a5d9787a5e22f14e02a5179047733c3f7edc17749` |
| `artifacts/fault_classification_metrics_v2.json` | `1a86c3a82a589354e66f2f0f8a06c16fb86a726ef7658e01ead6118bc6da1e83` |
| `artifacts/sensor_forecasting_metrics_v2.json` | `f893253922f32b84e9bb01a739745df502fa653ee5f62a6a92d13e2c72dbc46c` |
| `artifacts/recording_split_manifest_v2.csv` | `2f8807690f40ecc5527bb941e4ab6414a4c08dcf54d3f2f38474953162d11b6b` |

---

## 9. Known Operating Boundaries & Honest Disclaimers

1. **No Live ECU/CAN Hardware Claim:** The system operates on simulation-generated benchmark telemetry (MVEM dataset) and REST/CSV telemetry streams. No physical CAN transceiver is connected.
2. **Inherited Source Standardization & Simulation Scope:** In the upstream benchmark dataset, 16 source signals were standardized across the full simulation duration before publication. Downstream scalers and `PhysicsResidualTransformer` were fitted strictly on training partitions.
3. **Training vs. Serving Buffer Difference:** Offline forecasting features use historical context up to `t-9`, whereas the live API uses a strict 5-reading rolling buffer with boundary replication for unavailable earlier lags.
4. **Deterministic Point Forecasts:** Multi-output Ridge produces deterministic point forecasts without probabilistic confidence intervals; multi-step variance grows at `+5` and `+10` horizons and triggers `OOR` flags when physical limits are exceeded.
5. **7 Unmetered Channels & No Validated RUL:** `OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, and `AlternatorCurrent` are absent from the dataset and never fabricated. Speculative Remaining Useful Life (RUL) estimates are omitted without run-to-failure data.
6. **Software-Level Maintenance Retesting:** Post-maintenance verification confirms telemetry recovery under trained physics/ML models and does not guarantee physical mechanical teardown completion.

---

## 10. Project Documentation & Audit Reports

- **Final Completion Audit:** [AUTOGUARD_FINAL_COMPLETION_AUDIT.md](AUTOGUARD_FINAL_COMPLETION_AUDIT.md)
- **Final Reports:** [docs/final_reports/](docs/final_reports/)
  - [AUTOGUARD_V2_FINAL_ACCEPTANCE_REPORT.md](docs/final_reports/AUTOGUARD_V2_FINAL_ACCEPTANCE_REPORT.md)
  - [AUTOGUARD_AI_V2_FINAL_MASTER_ACCEPTANCE_REPORT.md](docs/final_reports/AUTOGUARD_AI_V2_FINAL_MASTER_ACCEPTANCE_REPORT.md)
- **Model Evaluation:** [docs/model_evaluation/](docs/model_evaluation/)
  - [AUTOGUARD_ACCURACY_IMPROVEMENT_REPORT.md](docs/model_evaluation/AUTOGUARD_ACCURACY_IMPROVEMENT_REPORT.md)
  - [MULTICLASS_ACCURACY_IMPROVEMENT_REPORT.md](docs/model_evaluation/MULTICLASS_ACCURACY_IMPROVEMENT_REPORT.md)
  - [XGBOOST_BINARY_AND_MULTICLASS_VERIFICATION_REPORT.md](docs/model_evaluation/XGBOOST_BINARY_AND_MULTICLASS_VERIFICATION_REPORT.md)
- **Architecture & System Design:** [docs/architecture/](docs/architecture/)
  - [CLAUDE_TECHNICAL_AUDIT_FINDINGS.md](docs/architecture/CLAUDE_TECHNICAL_AUDIT_FINDINGS.md)
  - [AUTOGUARD_AI_V2_INDEPENDENT_TECHNICAL_AUDIT_REPORT.md](docs/architecture/AUTOGUARD_AI_V2_INDEPENDENT_TECHNICAL_AUDIT_REPORT.md)
- **Acceptance & Regression Tests:** [docs/acceptance_tests/](docs/acceptance_tests/)
  - [AUTOGUARD_AI_V2_PRIORITY_FIX_AND_REGRESSION_REPORT.md](docs/acceptance_tests/AUTOGUARD_AI_V2_PRIORITY_FIX_AND_REGRESSION_REPORT.md)
  - [AUTOGUARD_V2_FINAL_UI_CLEANUP_REPORT.md](docs/acceptance_tests/AUTOGUARD_V2_FINAL_UI_CLEANUP_REPORT.md)
