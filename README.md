# AutoGuard AI — Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting

[![FastAPI](https://img.shields.io/badge/FastAPI-2.0.0-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.1.0-61DAFB.svg?style=flat&logo=react)](https://react.dev)
[![Three.js](https://img.shields.io/badge/Three.js-0.182-black.svg?style=flat&logo=three.js)](https://threejs.org)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=flat&logo=python)](https://python.org)
[![SQLite](https://img.shields.io/badge/SQLite-WAL%20Mode-003B57.svg?style=flat&logo=sqlite)](https://sqlite.org)
[![Tests](https://img.shields.io/badge/Tests-52%20Backend%20%7C%2013%20Frontend%20(100%25)-brightgreen.svg)]()

AutoGuard AI is an automotive-grade predictive maintenance and digital twin condition monitoring platform designed for turbocharged common-rail automotive diesel engines. The system integrates supervised condition screening, 10-class fault isolation, physics-informed residuals, multi-horizon autoregressive forecasting (+1, +3, +5, +10 steps), closed-loop maintenance work orders, fleet telemetry analytics, and an interactive **3D Diesel Engine Digital Twin** rendered directly in WebGL.

---

## 1. Core Architecture & Features

### 1.1 Supervised ML Classification & Diagnostics
- **17 Continuous Telemetry Signals:** Evaluates intake, turbocharging, EGR, and exhaust gas dynamics.
- **Binary Condition Screening:** Supervised classifier achieving **89.24% test accuracy**, **92.54% balanced accuracy**, and **99.56% fault precision** on untouched chronological test splits.
- **10-Class Fault Isolation:** Supervised multiclass model (**77.60% test accuracy**, **78.03% macro F1**) isolating:
  - `Healthy`
  - `EGVClog_10`, `EGVClog_20`, `EGVClog_30` (EGR valve restriction)
  - `MAFLowDrift_70`, `MAFLowDrift_80`, `MAFLowDrift_90` (Mass Air Flow sensor calibration drift)
  - `MAPLowDrift_70`, `MAPLowDrift_80`, `MAPLowDrift_90` (Manifold Absolute Pressure sensor calibration drift)
- **Composite State Resolution:** Explicitly flags `Conflicting Evidence (Inspection Required)` when supervised ML predicts Healthy ($p < \text{threshold}$) but physical residuals detect abnormal deviations across subsystems.

### 1.2 Dual Input-Mode Diagnostic Parity
- **Actual Physical Measurements Mode:** Accepts true engineering units (`RPM`, `Nm`, `g/s`, `kPa`, `°C`, `%`, `ppm`). Standardizes 16 continuous telemetry signals using automotive diesel baseline statistics while preserving commanded `EGR_position_desired` in direct `0–75%` scale.
- **Standardized Z-Score Mode:** Accepts model-native dimensionless features ($\mu \approx 0, \sigma \approx 1$).
- **Bit-for-Bit Parity:** Verified 100% matching diagnostic classification and residual scores across both input modes.

### 1.3 Multi-Horizon Ridge Forecasting & Safeguards
- **Chronological Window:** Enforces strict selection of the latest 5 chronological readings from the selected engine.
- **Multi-Step Horizons:** Predicts future sensor values at **+1, +3, +5, and +10 steps**.
- **Physical Safeguards:** Raw model outputs are preserved with zero silent numerical clamping. Predictions exceeding physical boundaries are clearly flagged with `OOR` badges and advisory warnings regarding autoregressive error accumulation.
- **Honest Verification:** Forecasts remain `Awaiting Verification` until subsequent true readings arrive on the same engine and scaling mode.

### 1.4 Interactive 3D Diesel Engine Digital Twin (Section 8)
- Located as the **final section** of the Digital Twin & Stream view.
- Realistic technical 3D visualization of an **Automotive Diesel Car Engine** (Inline-4 Turbocharged Common Rail Diesel) rendered with Three.js.
- **11 Identifiable Sub-Assemblies:**
  1. Engine Block & Crankcase (`EngRPM, EngTq`)
  2. Cylinder Head & Valve Cover (`InTemp, ExTemp`)
  3. Common Rail Fuel Injection System (`EngTq, EngRPM`)
  4. Air Intake Duct, MAF Sensor & Electronic Throttle Body (`MAF, InThrPos, InTemp`)
  5. Intake Manifold & Boost Plenum (`MAP, InTemp`)
  6. Turbocharger Unit (`HPCInPrs, HPCOutTemp, LPTOutTemp, MAP`)
  7. Charge-Air Cooler / Intercooler (`CACOutTemp, HPCOutTemp`)
  8. High-Pressure EGR Valve Assembly (`EGR_position_desired, PrsEGR, TempEGR`)
  9. EGR Cooler Heat Exchanger (`TempEGR, TempCoEGR, PrsEGR`)
  10. Exhaust Manifold & Downpipe (`ExTemp, PrsEGR`)
  11. Exhaust Aftertreatment (DPF/SCR) & Sensor Probes (`O2concEx, NOxconcEx, LPTOutTemp`)
- **Interactive Controls:** Orbit rotation, zoom, camera reset (`Reset View`), continuous turntable toggle (`Turntable Active/Paused`), and **Exploded Assembly View** separating housings across the cross-flow inline-4 layout.
- **Realistic Metallic Graphite Shading & Orthogonal Cyan Selection:** All 11 sub-assemblies share a consistent realistic metallic graphite grey / silver base material (`#69717d` - `#828b98`) with subtle reflections. When selected, ONLY that component highlights in vibrant **Cyan (`#22d3ee`)** with a 3D `BoxHelper` wireframe outline while all unselected components remain in metallic grey/silver. Fault status is displayed exclusively through the information panel (Red = Abnormal, Amber = Needs Attention, Green = Normal, Grey = Unmetered / Insufficient Evidence).
- **Unit & Input-Mode Integrity:** Strictly renders `z-score (σ)` (and `EGR_position_desired` in `0–75%`) in `standardized_zscore` mode versus real engineering units paired with calibrated model Z-scores in `physical_measurement` mode.
- **7 Unmetered Channels Disclaimer:** Explicitly labels uninstrumented channels (`OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, `AlternatorCurrent`) as `"Sensor Data Unavailable."` and never fabricates values.
- **Robust WebGL Fallback:** Graceful fallback to 2D telemetry inspector if WebGL is unavailable in headless or virtualized environments.

### 1.5 Closed-Loop Maintenance Lifecycle
- Automatic work-order creation for high-severity fault isolation.
- Technician workflow: `Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved`.
- Retest verification: Submitting faulty telemetry rejects resolution and keeps the work order active until fresh healthy telemetry confirms repair restoration.

### 1.6 Fleet Analytics & Engine Management
- Fleet classification filtering: `All Fleet`, `Operational`, `Test`, `Archived`.
- Telemetry quarantine: Corrupt or contaminated records (e.g. Reading #451) are strictly isolated from operational inference and analytics.
- Engine Management:
  - **Operation A (Archive/Reactivate):** Read-only lock preserving all historical records.
  - **Operation B (Permanent Deletion):** Pre-deletion impact summary, typed exact `engine_id` confirmation, transactional cascade deletion, and audit logging to `engine_deletion_audit`.

---

## 2. Technology Stack

- **Backend:** Python 3.10+, FastAPI 0.115+, Uvicorn, SQLite 3 (WAL mode, Foreign Keys ON), Pydantic v2.
- **Machine Learning:** Scikit-learn (HistGradientBoosting, Ridge), Joblib, NumPy, Pandas, PyArrow (Parquet).
- **Frontend:** React 19.1, Vite 6.4, Three.js 0.182, Lucide React icons.
- **Testing & QA:** Pytest (52 tests), Vitest (13 tests), Playwright Core headless WebGL acceptance.

---

## 3. Installation & Quickstart

### Prerequisites
- Python 3.10 or higher
- Node.js 18+ and npm

### Backend Setup
```powershell
# Navigate to project root
cd c:\Users\PALAK\Desktop\AutoGuard_AI

# Install Python dependencies (if not already installed)
pip install -r requirements.txt

# Start the FastAPI backend server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Backend API Base:** `http://127.0.0.1:8000`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Health Check Endpoint:** `http://127.0.0.1:8000/api/v1/health`

### Frontend Setup
```powershell
# Navigate to frontend directory
cd c:\Users\PALAK\Desktop\AutoGuard_AI\frontend

# Install dependencies (including Three.js)
npm install

# Start the Vite development server
npm run dev
```
- **Web Application URL:** `http://localhost:5173`

---

## 4. Test Suite Execution

### Backend Pytest Suite (52/52 Tests Passed)
```powershell
cd c:\Users\PALAK\Desktop\AutoGuard_AI
python -m pytest tests/ -v
```

### Frontend Vitest Suite (13/13 Tests Passed)
```powershell
cd c:\Users\PALAK\Desktop\AutoGuard_AI\frontend
npm test -- --run
```

### Production Build Verification
```powershell
cd c:\Users\PALAK\Desktop\AutoGuard_AI\frontend
npm run build
```

---

## 5. Frozen ML Artifact Cryptographic Hashes (SHA-256)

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

## 6. Known Operating Boundaries & Honest Disclaimers

1. **No Live ECU/CAN Hardware Claim:** The system interfaces with stored test-bench telemetry and REST simulated streams. No physical CAN transceiver is claimed to be connected.
2. **7 Unmetered Channels:** `OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, and `AlternatorCurrent` were not present in the training dataset and are never fabricated.
3. **Supervised Classification Boundaries:** Accuracy metrics reflect offline chronological benchmark splits. Diagnostics are in-silico screening tools, not guaranteed mechanical tear-down confirmations.
4. **No Validated RUL Claims:** Without run-to-failure labelled degradation data, speculative RUL extrapolations are omitted.
5. **Autoregressive Forecaster Variance:** Multi-step forecasts (+5, +10 steps) accumulate mathematical variance. Physical forecasts exceeding operational limits are flagged with `OOR` badges.

---

## 7. Project Documentation & Audit Reports

- **Final Completion Audit:** [AUTOGUARD_FINAL_COMPLETION_AUDIT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/AUTOGUARD_FINAL_COMPLETION_AUDIT.md)
- **Final Reports:** [docs/final_reports/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/final_reports/)
  - [AUTOGUARD_V2_FINAL_ACCEPTANCE_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/final_reports/AUTOGUARD_V2_FINAL_ACCEPTANCE_REPORT.md)
  - [AUTOGUARD_AI_V2_FINAL_MASTER_ACCEPTANCE_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/final_reports/AUTOGUARD_AI_V2_FINAL_MASTER_ACCEPTANCE_REPORT.md)
- **Model Evaluation:** [docs/model_evaluation/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/model_evaluation/)
  - [AUTOGUARD_ACCURACY_IMPROVEMENT_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/model_evaluation/AUTOGUARD_ACCURACY_IMPROVEMENT_REPORT.md)
  - [MULTICLASS_ACCURACY_IMPROVEMENT_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/model_evaluation/MULTICLASS_ACCURACY_IMPROVEMENT_REPORT.md)
  - [XGBOOST_BINARY_AND_MULTICLASS_VERIFICATION_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/model_evaluation/XGBOOST_BINARY_AND_MULTICLASS_VERIFICATION_REPORT.md)
- **Architecture & System Design:** [docs/architecture/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/architecture/)
  - [CLAUDE_TECHNICAL_AUDIT_FINDINGS.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/architecture/CLAUDE_TECHNICAL_AUDIT_FINDINGS.md)
  - [AUTOGUARD_AI_V2_INDEPENDENT_TECHNICAL_AUDIT_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/architecture/AUTOGUARD_AI_V2_INDEPENDENT_TECHNICAL_AUDIT_REPORT.md)
- **Acceptance & Regression Tests:** [docs/acceptance_tests/](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/acceptance_tests/)
  - [AUTOGUARD_AI_V2_PRIORITY_FIX_AND_REGRESSION_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/acceptance_tests/AUTOGUARD_AI_V2_PRIORITY_FIX_AND_REGRESSION_REPORT.md)
  - [AUTOGUARD_V2_FINAL_UI_CLEANUP_REPORT.md](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/docs/acceptance_tests/AUTOGUARD_V2_FINAL_UI_CLEANUP_REPORT.md)
