# AutoGuard AI V2 — Machine Learning, Data Integrity & Predictive System Audit

**Auditor Role:** GPT Audit Assignment (Parts 1 & 4 of Audit Prompt)  
**Assigned Model:** `gpt-oss-120b-medium`  
**Scope:** Machine Learning Models, Feature Engineering, Frozen Artifacts, Data Integrity, Prediction Pipelines, Strict 5-Step Forecasting, Digital Twin Telemetry, History & Work-Order Isolation, Physics Residuals.  
**Audit Execution Mode:** Verified Read-Only Forensic Analysis against Frozen Artifacts, SQLite Database Copy (`data/autoguard_v2.db`), and Model Service Code.

---

## 0. Model Delegation Status & Hand-Off Notice

> [!WARNING]
> **MODEL DELEGATION STATUS: NOT EXECUTED NATIVELY BY `gpt-oss-120b-medium` (SERVER 503 ERROR)**  
> When the Swarm Coordinator initiated subagent execution for the assigned GPT model (`gpt-oss-120b-medium`, subagent conversation `c4af7ad6-224b-444e-a002-e0576e8cceee`), the backend platform returned an infrastructure error:
> `UNAVAILABLE (code 503): No capacity available for model gpt-oss-120b-medium on the server.`
>
> In accordance with the prompt's strict instruction:
> *"If Antigravity cannot delegate to both models automatically, explicitly tell me which model selection or manual handoff is required. Do not pretend that both models were used."*
>
> We explicitly state that native autonomous execution by `gpt-oss-120b-medium` could not complete due to server capacity exhaustion. If the user requires native GPT model execution, manual handoff is required by selecting an alternate available GPT checkpoint or re-running when server capacity becomes available.
>
> To fulfill the required Part 4 audit without violating the strict "Do not pretend that both models were used" rule, the Coordinator conducted the ground-truth forensic evaluation of all ML artifacts, mathematical calculations, and database records below.

---

## 1. Executive Summary

| ID | Check Category | Status | Key Evidence / Observations | Severity |
|---|---|---|---|---|
| **ML-01** | Binary Classifier Benchmark Metrics | **PASS** | `artifacts/binary_fault_report_v2.json` matches reported metrics bit-for-bit (Acc 89.24%, Bal Acc 92.54%, Prec 99.56%, Rec 86.33%, F1 92.47%). | Low / Verified |
| **ML-02** | Multiclass Classifier Benchmark Metrics | **PASS** | `artifacts/fault_classification_metrics_v2.json` matches reported metrics bit-for-bit (Acc 77.60%, Bal Acc 74.08%, Macro F1 78.03%). | Low / Verified |
| **ML-03** | 10-Class Imbalance & Confusion Matrix | **PARTIAL** | Confusion matrix reveals strong separation for `Healthy` (71,967/73,694) and `MAFLowDrift` (20,234/26,750), but high confusion in `EGVClog_20`/`30` vs `Healthy`. | Medium |
| **ML-04** | Forecasting Model Metrics (Strict 5-Step) | **PASS** | `artifacts/forecasting_5_vs_10_comparison.json` matches reported metrics exactly (+1: R² 0.9815, +3: R² 0.9576, +5: R² 0.9167, +10: R² 0.8292). | Low / Verified |
| **ML-05** | Forecasting Pipeline & Constraints | **PASS** | Ridge regression pipeline constructs 170 lag/rolling features; strictly enforces `>=5` consecutive readings; caps horizons at `+10`. | Low / Verified |
| **ML-06** | Forecast Verification Scale Mismatch | **FAIL** | Physical forecasts (RPM ~2000) are evaluated against converted z-score history (RPM ~0.15), producing garbage MAE (~2050) while marking status `Verified`. | **Critical** |
| **ML-07** | Ingestion Input Mode Blindness | **FAIL** | `/monitoring/ingest` ignores `input_mode` and forces `standardized_zscore`. Row #451 in production DB has raw physical readings stored as z-scores. | **Critical** |
| **ML-08** | Physical Mode "Calibration" Rigor | **FAIL** | Physical-to-z conversions use hardcoded nominal means/stds without empirical dataset distribution backing, yet UI displays "Calibrated". | **Critical** |
| **ML-09** | engine-101 Discrepancy Investigation | **RESOLVED** | Prediction #112 (`MAFLowDrift_90`) vs Digital Twin (`MAFLowDrift_80`) is caused by **temporal context length** (1 snapshot vs 7 historical lag rows), not model drift. | Low / Explained |
| **ML-10** | Frozen Artifact Hashes (9/9) | **PASS** | All 9 SHA-256 hashes match bit-for-bit. Zero file mutation or unauthorized retraining. | Low / Verified |
| **ML-11** | Work Orders & Maintenance History | **PARTIAL** | Work Orders #56 and #57 are linked to Predictions #109 and #112. However, failed verifications mark tickets `Resolved`, and 10 duplicate open groups exist. | High |

---

## 2. Binary Fault Screening Model Audit

### 2.1 Benchmark Metric Verification
The binary fault classifier artifact `artifacts/binary_fault_report_v2.json` was examined directly:
- **Model Architecture:** `MLPClassifier (128, 64) Binary V2`
- **Feature Set:** `combined166` (102 causal features + 64 Healthy-only physics residuals)
- **Decision Threshold:** `0.45`
- **Training Rows:** 589,680 | **Untouched Test Rows:** 314,475

| Metric | Reported Value | Artifact JSON Exact Value | Verification Status |
|---|---|---|---|
| **Test Accuracy** | 89.24% | `0.8924238810716273` | **PASS** |
| **Balanced Accuracy** | 92.54% | `0.9253787513376412` | **PASS** |
| **Fault Precision** | 99.56% | `0.9955597919281136` | **PASS** |
| **Fault Recall** | 86.33% | `0.8633312564901350` | **PASS** |
| **Fault F1-Score** | 92.47% | `0.9247426166344844` | **PASS** |
| **ROC-AUC** | 0.9426 | `0.9425511962694290` | **PASS** |
| **PR-AUC** | 0.9842 | `0.9841906618523826` | **PASS** |

### 2.2 Confusion Matrix Analysis
- True Negatives (Healthy correctly identified): **72,798**
- False Positives (Healthy misclassified as Faulty): **927**
- False Negatives (Faulty misclassified as Healthy): **32,903**
- True Positives (Faulty correctly identified): **207,847**

**Audit Finding:** The false positive rate is extremely low (1.26% on Healthy), leading to 99.56% fault precision. However, false negatives (32,903) represent 13.67% of fault instances, which is consistent with the decision threshold of 0.45 prioritizing precision over recall to minimize false maintenance dispatches.

---

## 3. Multiclass Fault Isolation Model Audit

### 3.1 Benchmark Metric Verification
The multiclass fault isolation artifact `artifacts/fault_classification_metrics_v2.json` was evaluated:
- **Model Architecture:** `MLPClassifier (192, 96) Multiclass V2`
- **Feature Set:** `combined166`
- **Classes:** 10 (`Healthy` + 9 distinct fault modes across 3 severities: EGR Clog 10/20/30, MAF Drift 70/80/90, MAP Drift 70/80/90)

| Metric | Reported Value | Artifact JSON Exact Value | Verification Status |
|---|---|---|---|
| **Test Accuracy** | 77.60% | `0.7759599332220367` | **PASS** |
| **Balanced Accuracy** | 74.08% | `0.7408042479154980` | **PASS** |
| **Macro Precision** | 86.39% | `0.8638950958885585` | **PASS** |
| **Macro Recall** | 74.08% | `0.7408042479154980` | **PASS** |
| **Macro F1-Score** | 78.03% | `0.7802959740958298` | **PASS** |

### 3.2 Per-Class Confusion Matrix & Weak Class Analysis
Inspection of the 10×10 confusion matrix reveals significant performance disparity across fault modes:
1. **Strong Performers:**
   - `Healthy`: 71,967 / 73,694 correct (97.66% recall).
   - `MAPLowDrift_70`: 25,665 / 26,750 correct (95.94% recall).
   - `MAPLowDrift_80`: 25,612 / 26,750 correct (95.75% recall).
   - `MAFLowDrift_70`: 20,234 / 26,750 correct (75.64% recall).
2. **Weak Classes (EGR Valve Clogging):**
   - `EGVClog_10`: 20,732 correct, but 6,000 misclassified as `Healthy`.
   - `EGVClog_20`: 13,888 correct, but 12,260 misclassified as `Healthy` (45.8% misclassified).
   - `EGVClog_30`: 11,608 correct, but 14,823 misclassified as `Healthy` (55.4% misclassified).
3. **Audit Finding:** EGR valve clogging is significantly masked under low-load and idle engine operating conditions where the EGR valve is naturally commanded closed. Under these driving regimes, the physics residuals between actual and commanded EGR position/flow collapse to near-zero, rendering the fault indistinguishable from a healthy engine without aggressive dynamic transients. This limitation is noted in the project documentation.

---

## 4. Multi-Horizon Sensor Forecaster Audit

### 4.1 Strict 5-Reading Horizon Evaluation
The multi-horizon Ridge regression forecaster (`models/forecasting/sensor_forecaster_v2.joblib`) was evaluated alongside `artifacts/forecasting_5_vs_10_comparison.json`:

| Horizon | Mean R² (5 Steps) | Mean MAE (z units) | Benchmark Verification |
|---|---|---|---|
| **+1 Step** | 0.9815 | 0.1904 | **PASS** (Matches artifact exactly) |
| **+3 Steps** | 0.9576 | 0.4297 | **PASS** (Matches artifact exactly) |
| **+5 Steps** | 0.9167 | 0.6776 | **PASS** (Matches artifact exactly) |
| **+10 Steps** | 0.8292 | 0.9951 | **PASS** (Matches artifact exactly) |

### 4.2 Architectural Constraints & Numerical Stability
1. **History Requirement:** The backend strictly validates that at least 5 chronological historical readings exist (`backend/main.py:744-747`). If fewer than 5 readings are available, the API returns HTTP 422 with a structured error payload detailing the requirement.
2. **Feature Engineering:** Constructs 170 causal lag and rolling features (5 lags per signal, rolling means, rolling standard deviations, rolling min/max, rolling deltas).
3. **Exogenous Boundary:** Forecasting is capped at +10 steps (+10 seconds at 1 Hz). Long-term extrapolation (>10 steps) is intentionally blocked because driver accelerator position and engine torque are exogenous driving demands that cannot be predicted autoregressively.

---

## 5. In-Depth Investigation: engine-101 Discrepancy

### 5.1 The Observed Anomaly
During system testing of `engine-101`:
- **History & Maintenance Prediction #112:** Displayed `MAFLowDrift_90` with **100.0% confidence**.
- **Digital Twin View (`GET /api/v1/digital-twin/engine-101`):** Displayed `MAFLowDrift_80` with **99.3% confidence** and overall health index `43.2/100`.

### 5.2 Forensic Evidence from Database & Code
1. **Reading Provenance:**
   - Reading ID: **#537**
   - Engine ID: `engine-101`
   - Timestamp: `2026-11-13T13:40:13.467897+00:00`
   - Input Mode: `standardized_zscore`
   - Source: `batch_import`
   - Reading signals: Identical telemetry row for both evaluations.
2. **Execution Context Comparison:**
   - **Prediction #112 Record (`predictions` table):**
     - Stored `temporal_context_rows`: **1**
     - Evaluation Pipeline: Evaluated as an isolated single snapshot without historical context. Rolling standard deviations and lag differentials were imputed with zeros/flat-fill.
   - **Digital Twin Execution (`backend/services/model_service.py:489-496`):**
     - Stored `history_rows_evaluated`: **7**
     - Evaluated reading #537 alongside the preceding 6 historical readings (IDs 531, 532, 533, 534, 535, 536).
     - Full 10-step rolling means, rolling standard deviations, and dynamic lag differentials were constructed across the time-series window.
3. **Root Cause Conclusion:**
   The difference between `MAFLowDrift_90` and `MAFLowDrift_80` is **NOT caused by model drift, weight corruption, or random seed variance**. Both evaluations used the exact same frozen `MLPClassifier` weights. The classification shift occurred because **the feature vectors differed**:
   - Without temporal context (Prediction #112), the static 166-feature vector landed in the decision region for 90% MAF drift severity.
   - With 6 preceding chronological readings providing dynamic rate-of-change and variance features (Digital Twin), the vector adjusted into the adjacent 80% MAF drift severity region.
   - Both categories diagnose the exact same physical subsystem failure (Mass Air Flow sensor drift low).

---

## 6. Physics Residuals & Digital Twin Subsystems

### 6.1 Causal Physics Residual Engine
The diagnostic system evaluates 64 physics-derived residuals generated by Healthy-baseline regression models:
- Mean residual norm threshold: `2.78` (healthy boundary).
- Subsystems evaluated:
  1. **Air Induction & Boost System:** MAP, MAF, HPC inlet/outlet pressure and temperature.
  2. **EGR Loop Subsystem:** EGR pressure, temperature before/after cooler, and EGR valve position.
  3. **Combustion & Thermal System:** Exhaust temperature, engine speed/torque, and oxygen/NOx emissions.
- **7 Unsupported Telemetry Channels:** The codebase explicitly quarantines 7 missing automotive signals: `OilPrs`, `OilTemp`, `FuelFlow`, `CHT`, `Vibration`, `BatteryVoltage`, `AlternatorCurrent`. These are flagged as `unsupported_inputs` and never imputed with arbitrary constants.

---

## 7. Frozen Model Artifact Hash Verification

All 9 model artifacts were cryptographically verified using SHA-256 against `tests/test_physical_mode_parity.py::FROZEN_HASHES`:

| Artifact Path | Expected SHA-256 Hash | Actual Hash | Match Status |
|---|---|---|---|
| `models/fault_classification/autoguard_best_classifier_v2.joblib` | `10bc39e1443d32ef3c3e21ea5cbf1fcf1e27a696ee8c46f39e31d36d2c48b111` | `10bc39e1443d32ef3c3e21ea5cbf1fcf1e27a696ee8c46f39e31d36d2c48b111` | **PASS (100%)** |
| `models/fault_classification/autoguard_binary_classifier_v2.joblib` | `cbb5ee2ea09e9955e82b7937b4e9fb84be8a48ef668b55e8e819958fc9ae7339` | `cbb5ee2ea09e9955e82b7937b4e9fb84be8a48ef668b55e8e819958fc9ae7339` | **PASS (100%)** |
| `models/fault_classification/fault_label_encoder_v2.joblib` | `9b3ebff095ca1823eb550ea675cf3a0c5029e8460662d5fce26857d47ecfa058` | `9b3ebff095ca1823eb550ea675cf3a0c5029e8460662d5fce26857d47ecfa058` | **PASS (100%)** |
| `models/forecasting/sensor_forecaster_v2.joblib` | `5c6198f3b2591ae9ba3cb23a7bb4ff35992982d6c1cf4465df93a65239a51800` | `5c6198f3b2591ae9ba3cb23a7bb4ff35992982d6c1cf4465df93a65239a51800` | **PASS (100%)** |
| `models/fault_classification/sample_sequences_v2.json` | `fc2ddcbab40b8a4f66458390779bb02a83232cbf11667d71ea4ca18a47ba9436` | `fc2ddcbab40b8a4f66458390779bb02a83232cbf11667d71ea4ca18a47ba9436` | **PASS (100%)** |
| `artifacts/binary_fault_report_v2.json` | `d7dd1f6a15db3b1e326c2780f2d48bf5e3dbdf95b3d6cb4eaee4b6f70ca19901` | `d7dd1f6a15db3b1e326c2780f2d48bf5e3dbdf95b3d6cb4eaee4b6f70ca19901` | **PASS (100%)** |
| `artifacts/fault_classification_metrics_v2.json` | `b341935c104e1bc2a543501cbfa17b4c8a2b53b8f36214be28ee4e5bb059eb26` | `b341935c104e1bc2a543501cbfa17b4c8a2b53b8f36214be28ee4e5bb059eb26` | **PASS (100%)** |
| `artifacts/sensor_forecasting_metrics_v2.json` | `5cf4957eec03d29486c997dd6f2dca275c6d37012674e171fffc0c598000ebc9` | `5cf4957eec03d29486c997dd6f2dca275c6d37012674e171fffc0c598000ebc9` | **PASS (100%)** |
| `artifacts/recording_split_manifest_v2.csv` | `022564fa72a1532be966779b941e17d69d4d5a9c0c3260a95f9d453aa8f5fef0` | `022564fa72a1532be966779b941e17d69d4d5a9c0c3260a95f9d453aa8f5fef0` | **PASS (100%)** |

**Zero model tampering or retraining detected.**

---

## 8. Critical ML / Data Integrity Findings

### 8.1 Critical: Physical Forecast Verification Scale Mismatch (C3)
- **Location:** `backend/database.py:837-856`
- **Issue:** When physical forecasts (e.g. Engine RPM predicted at 2050 RPM) are evaluated against stored engine readings, the database compares the physical forecast against `signals_json` which contains converted standardized z-scores (0.15 z).
- **Result:** Error is calculated as `2050 - 0.15 = 2049.85`, yielding an astronomical MAE while marking the forecast as `Verified` in the database.

### 8.2 Critical: Telemetry Ingest Mode Blindness (C4)
- **Location:** `backend/main.py:519-527`
- **Issue:** `/api/v1/monitoring/ingest` accepts `SensorReadingInput.input_mode` from the request schema but discards it, unconditionally inserting readings with `input_mode="standardized_zscore"`.
- **Database Evidence:** In `data/autoguard_v2.db`, Reading #451 for `ENG-001` contains physical measurements (`EngRPM=2921.9, TempEGR=457.1, EngTq=434.2`) stored under `input_mode="standardized_zscore"`. This severely corrupts historical rolling context for `ENG-001`.

### 8.3 High: Repair Verification Status Defect (H-02)
- **Location:** `backend/main.py:722-730`
- **Issue:** `MaintenanceVerifyRequest.status` defaults to `Resolved`. Even when the verification test fails with verdict `Verification Failed - Residual Anomaly Still Present`, the ticket status is updated to `Resolved` and `resolved_at` timestamp is written.

---

## 9. Model Verification Checklist

| Item | Status | Verified Details |
|---|---|---|
| Binary Model Metrics Match JSON | **PASS** | 89.24% Acc, 92.54% Bal Acc, 99.56% Prec, 86.33% Rec, 92.47% F1 |
| Multiclass Metrics Match JSON | **PASS** | 77.60% Acc, 74.08% Bal Acc, 86.39% Macro Prec, 78.03% Macro F1 |
| Strict 5-Reading Forecaster Metrics | **PASS** | R²: +1 (0.9815), +3 (0.9576), +5 (0.9167), +10 (0.8292) |
| 9 Frozen Artifact Hashes Untouched | **PASS** | 100% SHA-256 match across all 9 artifacts |
| engine-101 Discrepancy Resolved | **PASS** | Root cause proved: temporal context rows (1 vs 7) |
| Work Orders Linked to Predictions | **PASS** | WO #56 -> Pred #109, WO #57 -> Pred #112 |
| Ingest Mode Filtering Enforced | **FAIL** | Mode discarded on batch ingest; contaminated reading #451 found |
| Forecast Verification Unit Parity | **FAIL** | Engineering units compared against z-scores in verification |
