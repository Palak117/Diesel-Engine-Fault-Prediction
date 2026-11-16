# AutoGuard AI V2 — Final Master Acceptance & Verification Report

**Project Title:** AutoGuard AI V2 — Intelligent Automotive Diesel Engine Predictive Maintenance System  
**Evaluation Target:** End-to-End Functional, Integrated, Tested, Refined 3D Digital Twin & Frozen Release Package  
**Report Date:** November 13, 2026  
**Auditor/Engineer:** Senior Full-Stack Engineer, Automotive 3D Engineer, ML Engineer & QA Release Auditor  
**Pre-Implementation Database Backup:** `data/autoguard_v2_backup_20261113_2311.db` (5,246,976 bytes, verified readable, `PRAGMA integrity_check` = `ok`)  
**Safety Pre-Migration Database Backup:** `data/autoguard_v2_backup_before_final_implementation.db` (5,070,848 bytes)  
**Master Test Suite:** 52 Backend Tests Passed (100%), 13 Frontend Tests Passed (100%), Vite Production Build Verified (0 Errors), Live Headless Chrome WebGL Verification Passed (0 Errors)  
**Release Readiness Decision:** **READY WITH DOCUMENTED OPERATIONAL BOUNDARIES**

---

## Executive Summary

AutoGuard AI V2 has completed final 3D Digital Twin geometric refinement, telemetry unit/mode parity correction, test-report reconciliation, live browser WebGL verification, and release freeze compliance across all project rules:
1. **Zero Retraining or Overwriting of ML Artifacts:** All 9 frozen machine-learning pipelines, label encoders, forecasters, and benchmark evaluation files match their baseline SHA-256 hashes bit-for-bit.
2. **Zero Historical Record Clearing:** Existing engines, telemetry records, predictions, forecasts, and maintenance work orders remain preserved in SQLite (`PRAGMA integrity_check = ok`, `0` foreign-key violations).
3. **Database Pre-Modification Safety Backups:** Verified safety copies remain preserved at `data/autoguard_v2_backup_20261113_2311.db` and `data/autoguard_v2_backup_before_final_implementation.db`.
4. **Refined Interactive 3D Inline-4 Turbocharged Common-Rail Diesel Engine (Section 8):** Positioned strictly as the final section (`Section 8`) at the bottom of Digital Twin & Stream without disturbing Sections 1–7. Upgraded from primitive shapes to recognizable cross-flow inline-4 diesel assemblies with mechanical piping continuity, camera controls (`Reset View`, `Turntable Active/Paused`, `Exploded View`), and WebGL fallback.
5. **Orthogonal Cyan Selection vs. 4-State Health Coloring:** Active component selection uses strictly **Cyan (`#22d3ee`)** borders and `THREE.BoxHelper` wireframe outlines and never turns unmetered or faulty components green. Health status uses Green (`Normal`), Amber (`Needs Attention`), Red (`Abnormal / Suspected Fault`), and Grey (`Unmetered / Insufficient Evidence`).
6. **Strict Telemetry Unit & Input-Mode Consistency:** Resolved the unit mismatch where standardized Z-scores (`signals`) were rendered with engineering units. Model-native `standardized_zscore` inputs display `z-score (σ)` (with `EGR_position_desired` in `% (0–75 raw)`), while `physical_measurement` records display stored engineering measurements (`raw_inputs`) paired with calibrated model Z-scores.
7. **Evidence-Based Component Health & Honest Scope:** Base assemblies without dedicated subsystem classifiers (`engine_block`, `cylinder_head`, `common_rail`) report `"Insufficient Evidence for Component-Level Diagnosis."` unless bound operating telemetry deviates, and uninstrumented channels explicitly state `"Sensor Data Unavailable."`. No live ECU/CAN hardware or validated RUL is claimed.

---

## 1. Features Working Prior to Refinement Phase

The following core capabilities were previously verified operational and remain preserved:
- **Supervised ML Classification Core:** Binary condition screening (89.24% test accuracy, 92.54% balanced accuracy, 99.56% fault precision) and 10-class fault isolation (77.60% test accuracy, 78.03% macro F1) over 17 required telemetry signals (`EGR_position_desired` + 16 standardized signals).
- **Physical Measurement Diagnostic Parity:** Automotive diesel baseline normalization converting engineering units (`RPM`, `Nm`, `%`, `g/s`, `kPa`, `°C`, `ppm`) to dimensionless model space ($Z$-score) with bit-for-bit classification parity.
- **Multi-Horizon Ridge Forecasting (+1/+3/+5/+10):** Chronological 5-step windowing restricted to the active engine and compatible input mode, unclipped raw mathematical outputs, and `OOR` out-of-range detection banners.
- **Conflicting Evidence Resolution:** Flags `Conflicting Evidence (Inspection Required)` when supervised classification predicts Healthy while subsystem physics residuals deviate abnormally.
- **Closed-Loop Maintenance Work Orders:** Automated high-severity work-order creation (`Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved`) with repair-verification gating and unique active ticket constraints.
- **Engine Management & Fleet Analytics:** Engine archive/reactivate (`POST /api/v1/engines/{engine_id}/archive`), typed-confirmation cascade permanent deletion (`DELETE /api/v1/engines/{engine_id}` + `engine_deletion_audit`), classification scope filters (`Operational`, `Test`, `Archived`), and `is_quarantined = 0` isolation (preserving quarantined Reading #451 outside inference/analytics).

---

## 2. Final Refinement & Bug Corrections

### 2.1 Telemetry Unit & Input-Mode Consistency Fix
- **Root Cause Identified:** `sensor_readings.signals_json` always stores dimensionless model-native Z-scores (`converted_signals`), whereas `raw_inputs_json` preserves original submitted values alongside `input_mode` (`physical_measurement` or `standardized_zscore`). Previously, Digital Twin views rendered standardized Z-scores directly with physical unit labels (`g/s`, `%`, `°C`).
- **Backend Fix (`backend/services/model_service.py` — `build_digital_twin_state`):**
  - Filters chronological `recent_readings` to match the latest reading's `input_mode` (`mode_matched_readings`, sliced to the latest 10 rows) so mixed scales are never combined into one sequence.
  - Exposes `last_reading_id`, `last_input_mode`, `last_raw_inputs`, and `operating_point_physical` while preserving backward-compatible `operating_point` keys.
- **Frontend Fix (`DigitalTwinView.jsx` & `Engine3DView.jsx`):**
  - `DigitalTwinView.jsx`: `Latest Operating Point` KPI displays an active mode badge (`Physical Mode` vs `Z-Score Mode`); subsystem evidence tables distinguish `Physical Reading (Model z)` from `Model Input (z / EGR%)`; Section 7 `Telemetry Stream` adds an `Input Mode` column (`Physical` vs `Z-Score`) and formats every cell using its own row's `input_mode` and `raw_inputs` vs `signals`.
  - `Engine3DView.jsx`: Displays `Physical Units Mode` vs `Standardized Z-Score Mode` header badges and strict per-signal formatting (`z-score (σ)` / `% (0–75 raw)` vs engineering units paired with `Calibrated model z`).

### 2.2 Evidence-Based Component Health & Array/Object Normalization
- Fixed `Engine3DView.jsx` to parse backend array-formatted `twin.subsystems` (`[{ subsystem_id, status, health_score, residual_rms_z, sensors }]`), legacy map formats, and `twin.sensor_diagnostics.sensor_statuses`.
- Enforced strict base-component honesty for assemblies lacking a dedicated subsystem ML classifier (`engine_block`, `cylinder_head`, `common_rail`): defaults to Grey (`Unmetered / Insufficient Evidence` — `"Insufficient Evidence for Component-Level Diagnosis."`) unless bound operating telemetry deviates (`Abnormal` / `Watch`).
- Standardized uninstrumented channel disclosures across inspector panels (`OilPrs`, `OilTemp`, `Vibration`, `CHT`, `FuelFlow`) with explicit `"Sensor Data Unavailable."` labels.

---

## 3. Refined 3D Inline-4 Turbocharged Common-Rail Diesel Architecture (Section 8)

All 11 sub-assemblies were sculpted in Three.js with parametric inline-4 cross-flow spatial layout (`+Z` intake side, `-Z` hot exhaust/turbo/EGR side, `-X` front belt/intercooler, `+X` rear flywheel/aftertreatment) and continuous `CatmullRomCurve3` + `TubeGeometry` piping:

| # | Component ID | Display Name | 3D Geometry Features | Signal Role | Bound Signals | Uninstrumented Channels |
|---:|:---|:---|:---|:---|:---|:---|
| 1 | `engine_block` | Engine Block, Crankcase & Sump | Ribbed cast-iron block, 4 honed bore sleeves & piston crowns, sump, timing cover, crank/alternator/water-pump pulleys + serpentine belt, rear ring-gear flywheel | Related Operating Telemetry | `EngRPM`, `EngTq` | `OilPrs`, `OilTemp`, `Vibration` (`Sensor Data Unavailable.`) |
| 2 | `cylinder_head` | Cylinder Head & DOHC Valve Cover | Cross-flow aluminum head deck, twin DOHC cam humps, oil filler neck, 4 recessed injector wells | Related Operating Telemetry | `InTemp`, `ExTemp` | `CHT` (`Sensor Data Unavailable.`) |
| 3 | `common_rail` | Common Rail High-Pressure Fuel Rail | Longitudinal forged rail, HP pump housing, rail pressure sensor/PCV pods, 4 curved stainless lines to vertical injectors | Related Operating Telemetry | `EngTq`, `NOxconcEx` | `FuelFlow` (`Sensor Data Unavailable.`) |
| 4 | `air_intake` | Air Intake Duct, MAF & Throttle Body | Pleated airbox, hot-film MAF metering barrel + connector, snorkel hose, electronic throttle body | Directly Measured (`intake_maf_subsystem`) | `MAF`, `InThrPos`, `InTemp`, `HPCInPrs` | — |
| 5 | `intake_manifold` | Intake Manifold Plenum & 4 Runners | Pressurized plenum chamber, MAP/IAT sensor boss, 4 curved tubular intake runners & head flanges | Directly Measured (`intake_maf_subsystem`) | `MAP`, `InTemp`, `InThrPos`, `MAF` | — |
| 6 | `turbocharger` | Turbocharger (Compressor & VGT Turbine) | Hot VGT turbine snail torus, oil-cooled CHRA bearing cartridge, cold compressor scroll, VGT actuator rod | Directly Measured (`boost_map_subsystem`) | `HPCInPrs`, `HPCOutTemp`, `MAP`, `LPTOutTemp` | — |
| 7 | `intercooler` | Charge Air Cooler (Intercooler) | Front-mounted bar-and-plate core with 11 louver rows, left/right end tanks, continuous hot & cooled boost pipes | Directly Measured (`boost_map_subsystem`) | `CACOutTemp`, `HPCOutTemp`, `MAP`, `InTemp` | — |
| 8 | `exhaust_manifold` | 4-into-1 Cast Exhaust Manifold | 4 swept cast-iron runners with port flanges converging into turbine inlet collector | Directly Measured (`exhaust_subsystem`) | `ExTemp`, `PrsEGR`, `O2concEx` | — |
| 9 | `egr_valve` | High-Pressure EGR Valve Assembly | Motorized EGR actuator head, cooling housing, exhaust manifold tap pipe | Directly Measured (`egr_subsystem`) | `EGR_position_desired`, `PrsEGR`, `TempEGR` | — |
| 10 | `egr_cooler` | EGR Cooler Heat Exchanger | Shell-and-tube stainless body, coolant nipples, crossover return tube to intake plenum | Directly Measured (`egr_subsystem`) | `TempCoEGR`, `TempEGR`, `PrsEGR` | — |
| 11 | `exhaust_aftertreatment` | Exhaust Downpipe, DPF & Emission Sensors | Flexible bellows downpipe, conical-capped DOC/DPF/SCR canister, tailpipe, O2, NOx, and LPTOutTemp probes | Directly Measured (`exhaust_subsystem`) | `LPTOutTemp`, `O2concEx`, `NOxconcEx`, `ExTemp` | — |

**Selection vs. Health Separation & Controls:**
- Active selection renders a dedicated **Cyan (`#22d3ee`) `THREE.BoxHelper`** outline in WebGL and Cyan chip borders (`#22d3ee`), strictly decoupled from health indicator dots/badges.
- Interactive controls: Orbit left-drag rotation, scroll zoom, right-drag pan, `Reset View` (`camera.position = (5.9, 3.35, 6.25)`), `Turntable Active/Paused`, `Exploded View`, non-overlapping bottom HUD legend + controls bar, and WebGL-less fallback mode.

---

## 4. Database Integrity Verification

Verified directly against live `data/autoguard_v2.db`:

| Verification Check | Target / Command | Verified Result | Status |
| :--- | :--- | :--- | :---: |
| **Low-Level B-Tree Integrity** | `PRAGMA integrity_check;` | `ok` | **PASS** |
| **Foreign Key Consistency** | `PRAGMA foreign_key_check;` | `0` violations | **PASS** |
| **Active Engines Count** | `SELECT COUNT(*) FROM engines;` | `50` | **PASS** |
| **Stored Telemetry Rows** | `SELECT COUNT(*) FROM sensor_readings;` | `330` | **PASS** |
| **Quarantined Telemetry Rows** | `SELECT COUNT(*) FROM sensor_readings WHERE is_quarantined=1;` | `1` (Reading #451 isolated) | **PASS** |
| **Predictions Logged** | `SELECT COUNT(*) FROM predictions;` | `127` | **PASS** |
| **Pre-Implementation Backup** | `data/autoguard_v2_backup_20261113_2311.db` | `5,246,976` bytes (`integrity_check = ok`) | **PASS** |
| **Pre-Migration Backup** | `data/autoguard_v2_backup_before_final_implementation.db` | `5,070,848` bytes | **PASS** |

---

## 5. Reconciled Test Suite & Browser Verification Results

### 5.1 Backend Pytest Suite (52/52 Passed — 100%, Reconciled Exact Per-File Counts)
Earlier report drafts contained a manual typo in per-file test counts (`25 + 4 + 14 + 5 + 3 + 12`) alongside the `52 passed` summary. Fresh `python -m pytest tests/ -v` execution confirms the exact **52** collected and passing test cases (`10 + 4 + 14 + 5 + 5 + 14 = 52`):

| Test File | Collected / Passed | Key Coverage |
| :--- | :---: | :--- |
| `tests/test_backend_api.py` | **10 passed** | Health, ML predictions, presets, forecasting, RUL refusal, Digital Twin, work orders, verification |
| `tests/test_controlled_fault_scenarios.py` | **4 passed** | Healthy baseline, MAF-only drift, MAP-only drift, combined MAF+MAP drift |
| `tests/test_final_master_verification.py` | **14 passed** | Multi-engine isolation, archive/reactivate, permanent deletion, input modes, forecasts, analytics, restart persistence |
| `tests/test_input_modes.py` | **5 passed** | Physical units catalog, physical vs Z-score parity, mode isolation, partial sensor plausibility |
| `tests/test_physical_mode_parity.py` | **5 passed** | Frozen SHA-256 artifact check, faulty/healthy row parity, safeguards, work order parity |
| `tests/test_priority_bug_fixes.py` | **14 passed** | Partial diagnosis fix, batch mode validation, quarantine #451 isolation, forecast verification, unique ticket index |
| **Total (`python -m pytest tests/ -v`)** | **52 passed** | `52 passed, 1 warning in 19.88s` (Starlette `BlockingPortal` deprecation warning only) |

### 5.2 Frontend Vitest Suite (13/13 Passed — 100%)
Executed via `npm --prefix frontend test -- --run` after final edits to `Engine3DView.jsx`, `DigitalTwinView.jsx`, and `Engine3DView.test.jsx`:

- `src/components/Engine3DView.test.jsx`: **9 passed** (Section 8 title/description, 11 component chips, Cyan `#22d3ee` selection vs Grey `unmetered` separation, `"Insufficient Evidence for Component-Level Diagnosis."`, `"Sensor Data Unavailable."`, `standardized_zscore` (`z-score (σ)`, no `g/s`/`%` corruption, `EGR_position_desired` `0–75 raw`), `physical_measurement` engineering units + calibrated Z-score, backend array-format `subsystems`/`sensor_diagnostics`, empty-telemetry handling, `SIMULATED DATA` badge & camera controls)
- `src/App.test.jsx`: **4 passed** (collapsible sidebar, 17 inputs, zero RUL UI, blank cleared inputs & multi-open accordions, 5-reading forecast gate, multi-engine switching & registration)
- **Summary:** `Test Files 2 passed (2)` · `Tests 13 passed (13)` · `Duration 10.72s`

### 5.3 Frontend Production Build (`npm --prefix frontend run build`)
```text
vite v6.4.6 building for production...
✓ 1643 modules transformed.
dist/index.html                     1.13 kB │ gzip:   0.66 kB
dist/assets/index-BlIah23l.css     11.03 kB │ gzip:   3.11 kB
dist/assets/index-CVF4G3dT.js   1,002.59 kB │ gzip: 263.17 kB
✓ built in 3.40s
```

### 5.4 Live Headless Chrome WebGL Verification (`verify_3d_refinement_and_units.mjs`)
Verified against live FastAPI (`127.0.0.1:8000`) and Vite (`127.0.0.1:5173`) with SwiftShader WebGL enabled:
- Zero console errors, zero uncaught page errors, zero HTTP $\ge 500$ responses.
- Confirmed vertical ordering: Section 7 `Telemetry Stream` (`y = 1717`) strictly above Section 8 `Engine3DView` (`y = 3328`).
- Confirmed active WebGL canvas (`720x500px`), turntable pause/resume, drag rotation, wheel zoom, `Reset View`, `Exploded View` / `Assemble Engine`, and all 11 component chips.
- Confirmed `ENG-001` Physical Mode, `ENG-WORK-ORDER-TEST` Exploded Fault Isolation (`MAF | Abnormal | 102.60 g/s | Calibrated model z: 2.100 σ`), `ENG-002` Standardized Z-Score unit integrity (`MAF | Abnormal | -3.159 z-score (σ)`), plus Diagnostic Workbench and Future Forecasting sanity.

---

## 6. Frozen Model & Artifact SHA-256 Verification Table (100% Match)

| Artifact Path | Expected Frozen SHA-256 Hash | Verified Actual Hash | Status |
| :--- | :--- | :--- | :---: |
| `models/fault_classification/autoguard_best_classifier_v2.joblib` | `1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374` | `1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374` | **MATCH** |
| `models/fault_classification/autoguard_binary_classifier_v2.joblib` | `5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c` | `5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c` | **MATCH** |
| `models/fault_classification/fault_label_encoder_v2.joblib` | `62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d` | `62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d` | **MATCH** |
| `models/forecasting/sensor_forecaster_v2.joblib` | `dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e` | `dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e` | **MATCH** |
| `artifacts/sample_sequences_v2.json` | `e7c0bd630ec1f27131f56ad4ee185a8784918c7335e9aebf8a9248d1ea26c376` | `e7c0bd630ec1f27131f56ad4ee185a8784918c7335e9aebf8a9248d1ea26c376` | **MATCH** |
| `artifacts/binary_fault_report_v2.json` | `68a9f5c18ab7cef01e9eb20a5d9787a5e22f14e02a5179047733c3f7edc17749` | `68a9f5c18ab7cef01e9eb20a5d9787a5e22f14e02a5179047733c3f7edc17749` | **MATCH** |
| `artifacts/fault_classification_metrics_v2.json` | `1a86c3a82a589354e66f2f0f8a06c16fb86a726ef7658e01ead6118bc6da1e83` | `1a86c3a82a589354e66f2f0f8a06c16fb86a726ef7658e01ead6118bc6da1e83` | **MATCH** |
| `artifacts/sensor_forecasting_metrics_v2.json` | `f893253922f32b84e9bb01a739745df502fa653ee5f62a6a92d13e2c72dbc46c` | `f893253922f32b84e9bb01a739745df502fa653ee5f62a6a92d13e2c72dbc46c` | **MATCH** |
| `artifacts/recording_split_manifest_v2.csv` | `2f8807690f40ecc5527bb941e4ab6414a4c08dcf54d3f2f38474953162d11b6b` | `2f8807690f40ecc5527bb941e4ab6414a4c08dcf54d3f2f38474953162d11b6b` | **MATCH** |

---

## 7. Master Verification Screenshot Gallery

### 7.1 Final 3D Refinement & Telemetry Unit/Mode Verification (`43_`–`47_`)
- **Physical Units & Input-Mode Stream Clarity (`ENG-001`):**
  - Workspace: [screenshots/43_digital_twin_units_and_stream_physical.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/43_digital_twin_units_and_stream_physical.png)
  - Artifact: [43_digital_twin_units_and_stream_physical.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/43_digital_twin_units_and_stream_physical.png)
- **Assembled Inline-4 Diesel Engine, Cyan Outline & Grey Insufficient Evidence (`ENG-001`):**
  - Workspace: [screenshots/44_digital_twin_3d_engine_assembled_cyan_selection.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/44_digital_twin_3d_engine_assembled_cyan_selection.png)
  - Artifact: [44_digital_twin_3d_engine_assembled_cyan_selection.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/44_digital_twin_3d_engine_assembled_cyan_selection.png)
- **Exploded 3D Fault Isolation with Physical Units & Calibrated Z-Score (`ENG-WORK-ORDER-TEST`):**
  - Workspace: [screenshots/45_digital_twin_3d_exploded_fault_isolation.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/45_digital_twin_3d_exploded_fault_isolation.png)
  - Artifact: [45_digital_twin_3d_exploded_fault_isolation.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/45_digital_twin_3d_exploded_fault_isolation.png)
- **Standardized Z-Score Mode Unit Integrity (`ENG-002` — `z-score (σ)`, Zero Physical Unit Leakage):**
  - Workspace: [screenshots/46_digital_twin_standardized_zscore_mode.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/46_digital_twin_standardized_zscore_mode.png)
  - Artifact: [46_digital_twin_standardized_zscore_mode.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/46_digital_twin_standardized_zscore_mode.png)
- **Future Forecasting Post-Refinement Sanity (`ENG-001`):**
  - Workspace: [screenshots/47_future_forecasting_sanity_after_3d_refinement.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/47_future_forecasting_sanity_after_3d_refinement.png)
  - Artifact: [47_future_forecasting_sanity_after_3d_refinement.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/47_future_forecasting_sanity_after_3d_refinement.png)
- **Metallic Graphite Grey / Silver 3D Engine & Orthogonal Cyan Selection (`ENG-001` — Screenshot 48):**
  - Workspace: [screenshots/48_digital_twin_3d_metallic_graphite_engine.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/48_digital_twin_3d_metallic_graphite_engine.png)
  - Artifact: [48_digital_twin_3d_metallic_graphite_engine.png](file:///C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots/48_digital_twin_3d_metallic_graphite_engine.png)

### 7.2 Prior End-to-End Acceptance Screenshots (`36_`–`42_`)
- Diagnostic Workbench (Physical Benchmark): [screenshots/36_diagnostic_workbench_physical_benchmark.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/36_diagnostic_workbench_physical_benchmark.png)
- Future Forecasting (Safeguards Active): [screenshots/37_future_forecasting_safeguards_active.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/37_future_forecasting_safeguards_active.png)
- Initial 3D Spatial View: [screenshots/38_digital_twin_3d_engine_spatial_view.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/38_digital_twin_3d_engine_spatial_view.png)
- Initial Exploded Component Inspector: [screenshots/39_digital_twin_3d_exploded_component_inspector.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/39_digital_twin_3d_exploded_component_inspector.png)
- History & Maintenance Lifecycle: [screenshots/40_history_maintenance_lifecycle_final.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/40_history_maintenance_lifecycle_final.png)
- Fleet Analytics Operational Filter: [screenshots/41_fleet_analytics_operational_filter.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/41_fleet_analytics_operational_filter.png)
- Engine Archive & Permanent Deletion Modal: [screenshots/42_manage_engine_archive_deletion_modal.png](file:///c:/Users/PALAK/Desktop/AutoGuard_AI/screenshots/42_manage_engine_archive_deletion_modal.png)

---

## 8. Launch Instructions

1. **Backend (`FastAPI`):**
   ```powershell
   cd c:\Users\PALAK\Desktop\AutoGuard_AI
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend (`Vite + React`):**
   ```powershell
   cd c:\Users\PALAK\Desktop\AutoGuard_AI\frontend
   npm run dev
   ```
3. Open `http://localhost:5173/` and navigate to **Digital Twin & Stream** $\rightarrow$ scroll to **Section 8** to interact with the 3D Inline-4 Turbocharged Common-Rail Diesel Engine Digital Twin.

---

## 9. Documented Operational Boundaries & Release Freeze Decision

1. **No Live ECU/CAN Hardware Connected:** Operates strictly over REST API and stored SQLite telemetry streams.
2. **Conceptual 3D Digital Twin Visualization:** Parametric Three.js engineering model driven by stored telemetry and physics residuals, not an OEM CAD mesh.
3. **Unmetered Physical Channels:** `OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, and `AlternatorCurrent` are absent from the training corpus and always display `"Sensor Data Unavailable."`.
4. **Offline Benchmark Generalization & Forecast Horizons:** Classification accuracies represent chronological offline test splits; multi-step Ridge forecasts accumulate variance at +5/+10 steps and trigger `OOR` indicators when bounds are exceeded; RUL estimation is omitted without run-to-failure labels.

**Final Release Freeze Status:** **READY WITH DOCUMENTED OPERATIONAL BOUNDARIES** — Codebase, frozen ML artifacts, database schema/backups, documentation, and verification evidence are frozen for handoff.
