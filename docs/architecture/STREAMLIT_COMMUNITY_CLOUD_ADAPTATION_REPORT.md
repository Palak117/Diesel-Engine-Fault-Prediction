# AutoGuard AI V2 — Streamlit Community Cloud Deployment Adaptation Report

**Official Project Title:** Machine Learning-Based Diesel Engine Fault Prediction and Predictive Maintenance  
**Target Platform:** [Streamlit Community Cloud](https://share.streamlit.io/)  
**GitHub Repository:** `https://github.com/Palak117/Diesel-Engine-Fault-Prediction`  
**Working Directory:** `C:\Users\PALAK\Desktop\AutoGuard_AI`  
**Report Date:** November 2026  

---

## 1. Executive Summary

To provide a publicly accessible, zero-cost cloud demonstration for academic presentation and peer evaluation, a standalone **Streamlit Community Cloud adaptation** was created under the dedicated [streamlit_app](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/streamlit_app) directory.

### Key Architectural Principles Followed:
1. **Non-Destructive Coexistence:** The existing React + Vite frontend (`frontend/`) and FastAPI backend (`backend/`) remain 100% intact and unedited. No files were removed or overwritten.
2. **Strict Model Freezing:** All four production machine learning artifacts (`Binary MLP V2`, `Multiclass MLP V2`, `Ridge Forecaster`, and `LabelEncoder`) are imported directly and reused as-is. Their cryptographic SHA-256 hashes match the baseline with 100% precision.
3. **Zero Logic Duplication:** The Streamlit application directly accesses `backend.services.model_service.ModelService`, `backend.services.physical_units`, `backend.services.sensor_diagnostics`, and `backend.database.DatabaseManager`. Preprocessing, feature scalers, temperature calibrations, and threshold logic are identical to the production FastAPI backend.
4. **Cloud-Native Database Resilience:** Addressed Streamlit Community Cloud's ephemeral filesystem by implementing automatic demo data seeding on initial container startup while maintaining full schema compatibility with SQLite.
5. **Ready for GitHub Push:** The local adaptation is fully verified with 68 passing automated tests (9 new Streamlit unit/integration tests and 59 existing backend tests). No Git commits or remote pushes have been made pending your authorization.

---

## 2. Directory Structure & New Files Inventory

All newly created files reside strictly within [streamlit_app/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/streamlit_app) and [tests/test_streamlit_adaptation.py](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/tests/test_streamlit_adaptation.py):

```text
AutoGuard_AI/
├── .python-version                      # Specifies Python 3.10 for Streamlit Cloud
├── STREAMLIT_COMMUNITY_CLOUD_ADAPTATION_REPORT.md # This deployment and verification report
├── streamlit_app/
│   ├── .streamlit/
│   │   └── config.toml                  # Dark automotive theme (cyan #00d4ff on navy #0b111e)
│   ├── components/
│   │   ├── __init__.py                  # Component package marker
│   │   ├── diagnostic_workbench.py      # Dual-mode 17-sensor diagnostic interface
│   │   ├── forecasting_view.py          # Multi-horizon trajectory curves (+1, +3, +5, +10)
│   │   ├── digital_twin_view.py         # 3D spatial diesel topology (Plotly WebGL)
│   │   ├── history_maintenance_view.py  # Work order management & post-repair verification gate
│   │   └── analytics_audit_view.py      # Syllabus benchmarks, candidate models & hash audit
│   ├── __init__.py                      # Package initialization
│   ├── app.py                           # Main Streamlit dashboard entrypoint & navigation
│   ├── utils.py                         # Cached services & automatic cloud database seeder
│   ├── requirements.txt                 # Pinned, lightweight cloud dependencies
│   ├── .python-version                  # Specifies Python 3.10 for Streamlit Cloud
│   └── README.md                        # Step-by-step cloud deployment documentation
└── tests/
    └── test_streamlit_adaptation.py     # 9 comprehensive verification tests
```

### Existing Files Modified:
> [!NOTE]
> **ZERO existing project files were modified.**  
> `git status` verifies that branch `main` is clean with origin, and only the authorized Streamlit deployment files exist as additions.

---

## 3. Machine Learning Model Artifacts & Cryptographic Verification

All 4 production models located in [models/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/models) were independently verified using cryptographic SHA-256 checksums:

| Model Role | File Path | File Size | SHA-256 Checksum | Status |
|---|---|---|---|:---:|
| **Binary Fault Classifier** | `models/fault_classification/autoguard_binary_classifier_v2.joblib` | 13.9 KB | `5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c` | **MATCH (100%)** |
| **Multiclass Fault Classifier** | `models/fault_classification/autoguard_best_classifier_v2.joblib` | 42.6 KB | `1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374` | **MATCH (100%)** |
| **Sensor Forecaster** | `models/forecasting/sensor_forecaster_v2.joblib` | 10.4 KB | `dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e` | **MATCH (100%)** |
| **Fault Label Encoder** | `models/fault_classification/fault_label_encoder_v2.joblib` | 1.3 KB | `62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d` | **MATCH (100%)** |

> [!IMPORTANT]
> No models were retrained, re-fitted, or modified. Inference thresholds (Binary: 0.50, Multiclass: argmax over 10 classes) and temperature scaling calibrations remain identical to the local FastAPI service.

---

## 4. Dependencies & Runtime Compatibility

To avoid the Python 3.14 build errors encountered previously on Render (e.g. `pydantic-core` metadata generation failures), the Streamlit deployment strictly pins the runtime environment:

### Pinned Python Version (`.python-version` and `streamlit_app/.python-version`):
```text
3.10
```

### Production Cloud Dependencies (`streamlit_app/requirements.txt`):
```text
streamlit==1.55.0
scikit-learn==1.7.2
pandas==2.3.3
numpy==2.2.6
joblib==1.5.3
plotly==7.1.0
pydantic==2.11.7
scipy==1.15.3
```

All selected packages have pre-built universal binary wheels on PyPI for Linux x86_64 and Windows, guaranteeing zero compilation errors during cloud deployment.

---

## 5. View-by-View Implementation & Adaptation

### 1. Diagnostic Workbench (`components/diagnostic_workbench.py`)
- **Dual Input Modes:** Full support for both **Standardized Z-Score Inputs** (mean 0, std 1) and **Physical Sensor Measurements** with engineering units (`°C`, `bar`, `RPM`, `g/s`, `%`).
- **17 Base Sensor Inputs:** Exhaust manifold temp, coolant temp, oil pressure, turbo boost, fuel rail pressure, engine RPM, torque, vibration RMS, etc.
- **Controlled Demo Presets:** One-click presets for Healthy Baseline, Piston Ring Scuffing, Fuel Injector Clogging, Turbocharger Wear, Low Oil Pressure, and Cooling Degraded.
- **Physical Validation & Physics Residuals:** Computes and displays thermodynamic checks (Temperature Difference `ΔT = T_exhaust - T_coolant`, Pressure Ratio `P_ratio = P_fuel / P_boost`).
- **Dual-Model Inference Outputs:**
  - Binary screening status: **HEALTHY** (Green) or **FAULT DETECTED** (Red) with calibrated probability and operational threshold indicator.
  - Multiclass fault isolation: Top predicted fault class with confidence, plus an interactive Plotly horizontal probability distribution across all 10 engine failure modes.
- **Diagnostic Calibration Card:** Shows offline benchmark metrics (89.24% binary screening, 77.60% 10-class isolation, 99.56% fault precision).

### 2. Future Forecasting (`components/forecasting_view.py`)
- **Strict 5-Reading Sequence Requirement:** Enforces the temporal lag structure (`L=5`) required by the Ridge Regression forecaster. Validates that exactly 5 historical points are provided before running inference.
- **Multi-Horizon Trajectories:** Generates simultaneous forecasts across `t+1`, `t+3`, `t+5`, and `t+10` steps.
- **Plotly Dynamic Trajectory Charts:** Visualizes multi-step sensor projections against warning thresholds (`Z = +2.0` and `Z = +3.0`).
- **Projected Fault Risk:** Evaluates whether forecasted sensor trajectories will breach operational safety envelopes into critical fault states.
- **Empirical Verification History:** Displays previous forecast runs and verification logs from the database.

### 3. Digital Twin Engine Schematic (`components/digital_twin_view.py`)
- **3D Spatial Topology Adaptation:** In the React application, the Digital Twin uses Three.js with custom GLTF/cylinder meshes. Because Streamlit runs server-side Python, an interactive **3D Plotly spatial engine schematic** was constructed.
- **11 Diesel Subsystems Mapped:** Visualizes Cylinder Head & Valvetrain, Cylinder Bore 1–4, Turbocharger Assembly, Intercooler, Exhaust Manifold, Crankcase, Fuel Rail & High-Pressure Pump, Cooling Radiator, Oil Sump & Filter, Air Intake Filter, and Starter & Flywheel.
- **Real-Time Health Indices:** Telemetry status gauges and subsystem health breakdown (Healthy: 100%, Degraded: 60%, Critical: 20%).
- **Clear Adaptation Disclosure:** Displays an explicit banner informing reviewers that this is a lightweight 3D Plotly spatial adaptation for zero-server cloud hosting, while the full React/Three.js WebGL application is available locally.

### 4. History & Maintenance (`components/history_maintenance_view.py`)
- **Complete Work Order Lifecycle:** Displays all maintenance tickets with severity badges, engine IDs, created timestamps, and resolution states (`PENDING`, `IN_PROGRESS`, `RESOLVED`).
- **Post-Repair Verification Gate:** Enforces AutoGuard AI's signature safety protocol:
  - Technicians cannot mark a work order as `RESOLVED` without running a clean verification diagnostic test.
  - Demonstrates the safety gate with one-click test injections (Healthy test clears ticket for resolution; Faulty test blocks resolution and logs an audit failure).
- **New Work Order Dispatcher:** Form to manually create and schedule service tickets for specific engines.

### 5. Analytics & Audit (`components/analytics_audit_view.py`)
- **Academic Benchmark Comparisons:** Full comparison table across all candidate architectures evaluated during research:
  - Binary: MLP V2 (Selected: 89.24% Acc, 92.54% Balanced Acc, 99.56% Prec, 86.33% Rec) vs Logistic Regression vs XGBoost Candidate.
  - Multiclass: MLP V2 (Selected: 77.60% Acc, 75.31% Balanced Acc) vs Random Forest vs XGBoost Candidate.
- **Fleet Scope Filters:** Interactive filtering by engine ID and date range for operational telemetry and residual trends.
- **Audit Defect Isolation:** Explicit documentation of isolated benchmark reading `#451` (unstable transient sensor anomaly quarantined from production evaluation).
- **Live Cryptographic Verification Card:** Computes and verifies live SHA-256 hashes of the on-disk `.joblib` files in real-time.

---

## 6. Database Persistence on Streamlit Community Cloud

Streamlit Community Cloud operates on **ephemeral Linux Docker containers**. When a container is restarted or goes to sleep after inactivity, local filesystem changes (including newly generated SQLite databases) are reset to the Git repository state.

### How AutoGuard AI Solves This:
1. **Automatic Demo Seeding (`seed_cloud_demo_data()` in `utils.py`):**
   - On container startup, the application automatically initializes the SQLite schema (`engines`, `sensor_telemetry`, `diagnostic_predictions`, `maintenance_logs`, `forecast_verifications`).
   - Automatically registers `ENG-001 — Fleet Engine Alpha` and `ENG-002 — Generator Backup Bravo`.
   - Seeds 10 baseline telemetry readings and initial diagnostic predictions.
   - Creates open maintenance tickets and forecast verifications so the app is immediately rich with interactive data upon cloud visitor arrival.
2. **Permanent Production Option (Optional):**
   - If permanent cross-session storage is desired for fleet records, `backend.database.DatabaseManager` is ready to connect to a cloud PostgreSQL database (e.g. Supabase, Neon, or Railway) by simply passing the connection URI via `st.secrets["DATABASE_URL"]`.

---

## 7. Automated Test Suite & Verification Results

### A. Dedicated Streamlit Adaptation Tests (`tests/test_streamlit_adaptation.py`):
9 focused unit and integration tests were developed and executed:
1. `test_01_model_loading_and_hashes`: Verifies all 4 models load and hashes match exact production keys.
2. `test_02_binary_prediction_pipeline`: Verifies healthy vs fault binary classification.
3. `test_03_multiclass_fault_isolation`: Verifies multi-class probability output and top fault labels.
4. `test_04_sensor_forecasting_pipeline`: Verifies 5-step sequential input validation and +1/+3/+5/+10 horizons.
5. `test_05_physical_measurement_conversion_parity`: Verifies physical unit conversion to standardized Z-scores.
6. `test_06_database_initialization_and_seeding`: Verifies schema creation and demo engine registration.
7. `test_07_post_repair_verification_gate`: Verifies that faulty tests block work order resolution and healthy tests pass.
8. `test_08_streamlit_components_importable`: Verifies all 5 component modules import without syntax or symbol errors.
9. `test_09_app_module_loadable`: Verifies `streamlit_app.app` loads cleanly.

**Result: 9 PASSED in 1.84s (100% Pass Rate).**

### B. Full Project Pytest Regression Suite:
Ran the entire project test suite across all 9 test modules:
```text
tests/test_audit_fixes_regression.py .....                               [  7%]
tests/test_backend_api.py ..........                                     [ 22%]
tests/test_controlled_fault_scenarios.py ....                            [ 27%]
tests/test_final_master_verification.py ..............                   [ 48%]
tests/test_forecast_deletion_endpoints.py ..                             [ 51%]
tests/test_input_modes.py .....                                          [ 58%]
tests/test_physical_mode_parity.py .....                                 [ 66%]
tests/test_priority_bug_fixes.py ..............                          [ 86%]
tests/test_streamlit_adaptation.py .........                             [100%]

======================= 68 passed, 1 warning in 19.28s ========================
```
**Result: 68 PASSED, 0 FAILURES (100% Pass Rate).**

### C. Streamlit Headless AppTest Simulation:
Executed Streamlit's official testing engine (`streamlit.testing.v1.AppTest`) across all 5 navigation views:
- Diagnostic Workbench: **0 exceptions**
- Future Forecasting: **0 exceptions**
- Digital Twin: **0 exceptions**
- History & Maintenance: **0 exceptions**
- Analytics & Audit: **0 exceptions**

---

## 8. Exact Step-by-Step Instructions to Deploy to Streamlit Community Cloud

### Step 1: Connect to Streamlit Community Cloud
1. Navigate to **[share.streamlit.io](https://share.streamlit.io/)** and sign in with your GitHub account (`Palak117`).
2. Click **"New app"** (or **"Create app"**).
3. Select **"Use existing repo"**.
4. Configure the deployment settings:
   - **Repository:** `Palak117/Diesel-Engine-Fault-Prediction`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app/app.py`
   - **App URL:** Customize if desired (e.g., `autoguard-ai.streamlit.app`)
5. Click **"Advanced settings"** (optional):
   - Python version: select **3.10**
6. Click **"Deploy!"**.

### Step 2: Deployment Verification
Streamlit Cloud will:
1. Clone the repository.
2. Read `streamlit_app/requirements.txt` and install pre-built wheels.
3. Launch `streamlit_app/app.py`.
4. Automatically initialize the database and seed `ENG-001`.
5. The live dashboard will be accessible publicly across desktop, tablet, and mobile browsers.
