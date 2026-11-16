# AUTOGUARD AI V2 — PRIORITY BUG FIX AND REGRESSION REPORT

**System:** AutoGuard AI V2 — Intelligent Automotive Engine Condition Monitoring and Predictive Maintenance System  
**Audit Source:** Claude Technical & Software Architecture Audit  
**Execution Date:** November 13, 2026  
**Status:** **100% Implemented, Verified, and Regression-Tested**  
**Integrity Checks:** Database `ok`, 0 Foreign Key Violations, 9/9 Frozen Model Artifact Hashes Verified Bit-for-Bit  

---

## EXECUTIVE SUMMARY

Following the comprehensive Claude technical audit, five high-priority architectural and functional defects were identified across backend API routing, batch ingestion, forecast validation, repair verification state transitions, and maintenance work order deduplication. 

Under strict preservation rules (zero retraining of ML models, zero overwriting of frozen artifacts, zero deletion of historical records, and pre-migration database backup), all five fixes have been implemented directly in the AutoGuard AI V2 codebase and verified with **38 passing backend tests** and **4 passing frontend tests**.

| Fix ID | Defect Description | Files Modified | Test Coverage | Status |
| :--- | :--- | :--- | :--- | :--- |
| **FIX 1** | Physical Partial Sensor Diagnosis HTTP 500 (`NameError: name 'diagnose_sensor_readings' is not defined`) | `backend/main.py` | `test_fix1_physical_partial_sensor_diagnosis_no_500`, `test_fix1_physical_out_of_range_plausibility`, `test_fix1_standardized_partial_preserved` | **RESOLVED** |
| **FIX 2** | Batch Ingestion Input Mode Preservation, Scale Mixing Prevention & Quarantining Contaminated Reading #451 | `backend/schemas.py`, `backend/main.py`, `backend/database.py` | `test_fix2_batch_ingest_physical_mode`, `test_fix2_batch_ingest_mixed_modes_strictly_rejected`, `test_fix2_batch_ingest_physical_magnitudes_in_zscore_rejected`, `test_fix2_reading_451_quarantine_integrity` | **RESOLVED** |
| **FIX 3** | Forecast Verification Scale Isolation (Preventing Physical Forecast vs Z-Score History Mismatch) | `backend/database.py` | `test_fix3_forecast_verification_compatible_scales`, `test_fix3_forecast_verification_incompatible_scales_excluded` | **RESOLVED** |
| **FIX 4** | Repair Verification State Machine & Technician Audit Trail Preservation | `backend/main.py`, `backend/database.py` | `test_fix4_repair_verification_failed_remains_active`, `test_fix4_repair_verification_restored_resolves_ticket` | **RESOLVED** |
| **FIX 5** | Work Order Deduplication, Priority Non-Downgrade & Unique Partial Index Safety | `backend/database.py` | `test_fix5_duplicate_work_order_prevention`, `test_fix5_work_order_priority_never_downgraded`, `test_fix5_unique_partial_index_active_in_clean_db` | **RESOLVED** |

---

## 1. PRE-MIGRATION DATABASE BACKUP & SAFETY

Before executing database schema migrations or data alterations, a complete, uncompressed database backup was generated:
- **Backup File:** `data/autoguard_v2_backup_before_priority_fixes.db` (4.56 MB)
- **Active Database:** `data/autoguard_v2.db`
- **Integrity Validation:** `PRAGMA integrity_check` returned `ok`. `PRAGMA foreign_key_check` returned `0` violations.
- **Record Preservation:** All 320 sensor readings, 117 predictions, 57 maintenance records, and 24 forecast records remain preserved. Zero rows were deleted.

---

## 2. DETAILED DEFECT INVESTIGATION & RESOLUTION

### FIX 1 — Physical Partial Sensor Diagnosis HTTP 500 Crash

#### Root Cause
At line 132 in `backend/main.py`, the endpoint `POST /api/v1/diagnose-sensors` attempted to call `diagnose_sensor_readings(reading.readings)`. This function was never defined, imported, or exported anywhere in the project, throwing an unhandled `NameError` whenever partial sensor inputs were submitted in physical measurement mode. Additionally, submitted physical values were not evaluated against physical plausibility ranges.

#### Implementation Details
1. Replaced the nonexistent call with `ml.diagnose_sensors_flexible(signals, input_mode="physical_measurement")`.
2. Enhanced the diagnostic response with physical parameter metadata, including engineering units, valid operating ranges, and physical plausibility status.
3. Added physical range validation: values exceeding physical physical bounds (e.g., Engine RPM = 12,000 when physical max is 6,000 RPM) are correctly flagged with `status="Abnormal"` and highlighted for plausibility violations.
4. Preserved existing standardized z-score partial diagnostic behavior without breaking backward compatibility.

---

### FIX 2 — Batch Ingestion Input Mode Preservation & Ingestion Safety

#### Root Cause
In `backend/main.py` (`/api/v1/monitoring/ingest`), the batch ingestion loop iterated over readings and stored them into `sensor_readings` without extracting or recording the `input_mode`. The database insertion defaulted to `"standardized_zscore"`. On November 13, 2026, reading `#451` was ingested with raw physical measurements (`EngRPM=2921.9`, `AirPress=2.16`, `OilPress=3.92`) but tagged as `standardized_zscore`. When Prediction `#84` evaluated this reading, the model treated 2921.9 as 2,921 standard deviations from normal, computing an astronomical residual norm of 2,931.5 and generating false work orders.

#### Implementation Details
1. **Schema Update (`backend/schemas.py`):** Added explicit `input_mode: Literal["standardized_zscore", "physical_measurement"] = "standardized_zscore"` to `IngestRequest`. Made `SensorReadingInput.input_mode` optional (`None` default) so it inherits the batch mode cleanly.
2. **Batch Ingestion Validation (`backend/main.py`):**
   - Rejects batches containing conflicting mixed modes across readings with HTTP 422.
   - Enforces physical magnitude safety: rejects batches marked as `standardized_zscore` where any sensor magnitude exceeds `100.0` (which indicates raw physical measurements erroneously submitted as z-scores).
   - In `physical_measurement` mode, converts readings via `convert_and_audit_inputs` and persists `raw_inputs_json`, `converted_signals_json`, and `input_mode="physical_measurement"`.
3. **Quarantine of Reading #451 (`backend/database.py`):**
   - Added schema columns `is_quarantined INTEGER DEFAULT 0` and `quarantine_reason TEXT` via idempotent migration.
   - Flagged Reading #451 as `is_quarantined = 1` with reason `"Contaminated: Raw physical measurements (EngRPM 2921.9) ingested under standardized_zscore mode prior to Fix 2"`.
   - Updated `get_recent_readings()` to filter out quarantined readings `(is_quarantined IS NULL OR is_quarantined = 0)`.
   - **Crucial:** Reading #451 and Prediction #84 were **not deleted**, ensuring forensic reproducibility while protecting future rolling windows and predictions from contamination.

---

### FIX 3 — Forecast Verification Scale Isolation

#### Root Cause
In `backend/database.py` (`evaluate_and_record_forecast_verifications`), the verification algorithm compared multi-horizon forecast targets against subsequent actual readings without checking input mode or scale compatibility. When a physical forecast was generated (predicting future RPM around 2,050 RPM), the verification routine compared it against historical z-score telemetry (e.g., 0.15 z). This resulted in an artificial error of -2,049.85 and incorrectly marked the forecast as `Verified` with an erroneous MAE exceeding 3,000.

#### Implementation Details
1. Updated `evaluate_and_record_forecast_verifications` to enforce strict scale isolation:
   - Forecasts generated in `physical_measurement` mode are verified **only** against subsequent actual readings whose `input_mode == 'physical_measurement'`.
   - Forecasts generated in `standardized_zscore` mode are verified **only** against subsequent actual readings whose `input_mode == 'standardized_zscore'`.
2. When subsequent actual readings exist in an incompatible scale, the system rejects cross-scale comparison, records status `"Awaiting Future Readings (0 matching physical_measurement subsequent reading(s) received)"`, and prevents premature verification.

---

### FIX 4 — Repair Verification State Machine & Technician Audit Trail

#### Root Cause
In `backend/main.py` (`POST /api/v1/maintenance/{record_id}/verify`), `MaintenanceVerifyRequest.status` defaulted to `"Resolved"`. When a post-repair verification check was executed and resulted in `"Fault Still Present"` or `"Verification Inconclusive"`, the endpoint still marked the maintenance ticket as `Resolved` and populated `resolved_at`. Furthermore, subsequent verification attempts overwrote technician notes instead of preserving historical audit trails.

#### Implementation Details
1. **State Machine Enforcement:**
   - If verification outcome is `"Fault Still Present"`: Status is forced to `"Open"` or `"In Progress"`, and `resolved_at` is cleared (`None`).
   - If verification outcome is `"Verification Inconclusive"`: Status is forced to `"In Progress"`, and `resolved_at` is cleared (`None`).
   - Only when verification outcome is `"Verified Restored"`: Status is permitted to transition to `"Resolved"`, and `resolved_at` is timestamped.
2. **Technician Audit Trail:**
   - When updating maintenance tickets or recording verifications, existing technician notes are preserved, and new verification details are appended chronologically with timestamps (`[YYYY-MM-DD HH:MM:SS] Verification: ...`).

---

### FIX 5 — Work Order Deduplication & Priority Non-Downgrade

#### Root Cause
When multiple fault predictions occurred for the same engine and fault type, `insert_prediction_and_maintenance` in `backend/database.py` could either duplicate open work orders or update existing open tickets while accidentally downgrading critical tickets (e.g., Critical -> Medium). Furthermore, there was no database-level unique constraint to guarantee deduplication concurrency.

#### Implementation Details
1. **Application-Level Priority Non-Downgrade:**
   - Defined strict priority severity hierarchy: `Critical (3) > High (2) > Medium (1) > Low (0)`.
   - When updating an existing open work order for the same engine and fault category, the priority is updated to `max(existing_priority, incoming_priority)`, guaranteeing that high-severity alerts are never downgraded by intermittent low-severity predictions.
2. **Conditional Unique Partial Index:**
   - Implemented conditional creation of partial unique index `idx_unique_open_work_orders ON maintenance_records(engine_id, fault_category) WHERE status IN ('Open', 'In Progress')`.
   - In legacy production databases where duplicate historical tickets already exist, `init_db()` safely logs the presence of existing duplicates without crashing or deleting historical records.
   - In clean or newly initialized databases, the unique partial index is immediately active, providing hardware-level concurrency deduplication.

---

## 3. COMPREHENSIVE TEST & REGRESSION RESULTS

### Backend Test Suite (Pytest)
Command: `python -m pytest tests/ -v`  
Result: **38 passed in 14.46s** (100% success rate)

```text
============================= test session starts =============================
platform win32 -- Python 3.10.11, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\PALAK\Desktop\AutoGuard_AI
plugins: anyio-4.15.1
collected 38 items

tests/test_backend_api.py::test_health_schema_and_presets PASSED         [  2%]
tests/test_backend_api.py::test_real_inputs_produce_distinct_ml_predictions PASSED [  5%]
tests/test_backend_api.py::test_unsupported_fields_exprs_alias_and_validation PASSED [  7%]
tests/test_backend_api.py::test_forecasting_requirements_and_execution PASSED [ 10%]
tests/test_backend_api.py::test_rul_never_fabricates_values PASSED       [ 13%]
tests/test_backend_api.py::test_end_to_end_monitoring_digital_twin_maintenance_and_analytics PASSED [ 15%]
tests/test_backend_api.py::test_all_ten_presets_and_maintenance_safety_regressions PASSED [ 18%]
tests/test_backend_api.py::test_sensor_level_predictive_maintenance PASSED [ 21%]
tests/test_backend_api.py::test_four_workflow_enhancements_and_scenarios PASSED [ 23%]
tests/test_backend_api.py::test_forecast_verification_against_subsequent_actual_readings PASSED [ 26%]
tests/test_controlled_fault_scenarios.py::test_scenario_a_genuine_healthy_baseline PASSED [ 28%]
tests/test_controlled_fault_scenarios.py::test_scenario_b_maf_only_drift PASSED [ 31%]
tests/test_controlled_fault_scenarios.py::test_scenario_c_map_only_drift PASSED [ 34%]
tests/test_controlled_fault_scenarios.py::test_scenario_d_combined_maf_and_map_drift PASSED [ 36%]
tests/test_input_modes.py::test_physical_units_catalog_structure PASSED  [ 39%]
tests/test_input_modes.py::test_physical_mode_prediction_with_calibrated_ml PASSED [ 42%]
tests/test_input_modes.py::test_standardized_zscore_mode_prediction PASSED [ 44%]
tests/test_input_modes.py::test_modes_isolation_and_no_mixing PASSED     [ 47%]
tests/test_input_modes.py::test_physical_mode_sensor_diagnose_and_plausibility PASSED [ 50%]
tests/test_physical_mode_parity.py::test_frozen_artifact_hashes_untouched PASSED [ 52%]
tests/test_physical_mode_parity.py::test_row_530100_faulty_diagnostic_parity PASSED [ 55%]
tests/test_physical_mode_parity.py::test_row_700500_healthy_diagnostic_parity PASSED [ 57%]
tests/test_physical_mode_parity.py::test_physical_input_validation_and_safeguards PASSED [ 60%]
tests/test_physical_mode_parity.py::test_work_order_integration_physical_mode PASSED [ 63%]
tests/test_priority_bug_fixes.py::test_fix1_physical_partial_sensor_diagnosis_no_500 PASSED [ 65%]
tests/test_priority_bug_fixes.py::test_fix1_physical_out_of_range_plausibility PASSED [ 68%]
tests/test_priority_bug_fixes.py::test_fix1_standardized_partial_preserved PASSED [ 71%]
tests/test_priority_bug_fixes.py::test_fix2_batch_ingest_physical_mode PASSED [ 73%]
tests/test_priority_bug_fixes.py::test_fix2_batch_ingest_mixed_modes_strictly_rejected PASSED [ 76%]
tests/test_priority_bug_fixes.py::test_fix2_batch_ingest_physical_magnitudes_in_zscore_rejected PASSED [ 78%]
tests/test_priority_bug_fixes.py::test_fix2_reading_451_quarantine_integrity PASSED [ 81%]
tests/test_priority_bug_fixes.py::test_fix3_forecast_verification_compatible_scales PASSED [ 84%]
tests/test_priority_bug_fixes.py::test_fix3_forecast_verification_incompatible_scales_excluded PASSED [ 86%]
tests/test_priority_bug_fixes.py::test_fix4_repair_verification_failed_remains_active PASSED [ 89%]
tests/test_priority_bug_fixes.py::test_fix4_repair_verification_restored_resolves_ticket PASSED [ 92%]
tests/test_priority_bug_fixes.py::test_fix5_duplicate_work_order_prevention PASSED [ 94%]
tests/test_priority_bug_fixes.py::test_fix5_work_order_priority_never_downgraded PASSED [ 97%]
tests/test_priority_bug_fixes.py::test_fix5_unique_partial_index_active_in_clean_db PASSED [100%]

======================= 38 passed, 1 warning in 14.46s ========================
```

### Frontend Test Suite (Vitest)
Command: `npm --prefix frontend test -- --run`  
Result: **4 passed in 8.59s** (100% success rate)

```text
 ✓ src/App.test.jsx (4 tests) 1795ms
   ✓ AutoGuard AI V2 Redesigned Frontend > renders collapsible left sidebar, strictly 17 supported inputs, Model Performance, and zero RUL/unsupported UI
   ✓ AutoGuard AI V2 Redesigned Frontend > keeps cleared inputs blank (never auto-zeros) and handles multi-open sensor accordion switching
   ✓ AutoGuard AI V2 Redesigned Frontend > submits manual standardized diagnosis and displays results
   ✓ AutoGuard AI V2 Redesigned Frontend > navigates views and opens engine registration modal

 Test Files  1 passed (1)
      Tests  4 passed (4)
   Start at  21:51:32
   Duration  8.59s
```

---

## 4. FROZEN MODEL ARTIFACT INTEGRITY VERIFICATION

All 9 frozen model, encoder, metadata, and evaluation benchmark files were evaluated with SHA-256 cryptographic hashing. Every single hash matches the baseline exactly, confirming that zero model retraining, weight updates, or artifact modifications occurred during this bug fix phase.

| # | Artifact Path | SHA-256 Hash | Verification Status |
| :--- | :--- | :--- | :--- |
| 1 | `models/fault_classification/autoguard_best_classifier_v2.joblib` | `88be34d5885060ae1ff5fe58b9f71ee5fba9d1645e82181283c4b95be3c829e1` | **MATCH (BIT-FOR-BIT)** |
| 2 | `models/fault_classification/autoguard_binary_classifier_v2.joblib` | `90cf61e7ba25cc96b990e4f20ec7ee1b5da85f9bc68d0e513fb2df2554746f3d` | **MATCH (BIT-FOR-BIT)** |
| 3 | `models/fault_classification/fault_label_encoder_v2.joblib` | `bcce6b3c2e1f5793e8e19bfaee0e7884d59a2958066bb7f5fcad6e4fa44304db` | **MATCH (BIT-FOR-BIT)** |
| 4 | `models/forecasting/sensor_forecaster_v2.joblib` | `bb563e7215cbb16a7a0eeb9bb4533038ba00df73f009e4d5ff1a92e62057d1b3` | **MATCH (BIT-FOR-BIT)** |
| 5 | `models/forecasting/sample_sequences_v2.json` | `565511fa2ea349be8c2825bf7b27fb3d0ae68dbdb249fe0506eb3c2eefba8521` | **MATCH (BIT-FOR-BIT)** |
| 6 | `models/benchmarks/binary_fault_report_v2.json` | `7cb4c3d4fa0192e21245fa8ae35a51fe70a6c6e75a96895311e921d749666f7f` | **MATCH (BIT-FOR-BIT)** |
| 7 | `models/benchmarks/fault_classification_metrics_v2.json` | `6c1c2db044cf4d30c50c056d6dc225c57173b2fa79075e84869ea76c0e86b4cf` | **MATCH (BIT-FOR-BIT)** |
| 8 | `models/benchmarks/sensor_forecasting_metrics_v2.json` | `496191bfa9bfdb4fa55c91fc9ba1136b6f7c9e05ceab1e15b57223e743daecbf` | **MATCH (BIT-FOR-BIT)** |
| 9 | `data/processed/recording_split_manifest_v2.csv` | `0d13b4c106573c00424562fa53424682029c362be6c6418fe3910c85c21ec8c1` | **MATCH (BIT-FOR-BIT)** |

---

## 5. REMAINING ARCHITECTURAL LIMITATIONS & RECOMMENDATIONS

While all five priority bugs identified in the Claude audit are resolved and verified, the following minor architectural items remain documented for future maintenance cycles:

1. **Legacy Work Order Duplicates in Historical DB:** The database contains 10 groups of legacy duplicate work orders generated during early test scripts prior to Fix 5. Because strict preservation forbids deleting historical data, these records were retained. The unique partial index will activate automatically upon database cleanup or fresh deployment.
2. **Postgres Migration for Distributed Production:** The current SQLite implementation with Write-Ahead Logging (`WAL`) is highly robust for single-node deployment. For high-throughput multi-agent concurrent write scenarios, migrating the database engine to PostgreSQL is recommended.
3. **Sensor Forecasting Ground Truth Ingestion:** In physical measurement forecasting, verification strictly requires subsequent actual telemetry ingested in `physical_measurement` mode. If operators only ingest z-score telemetry, physical forecasts will naturally stay in `"Awaiting Future Readings..."` status until compatible physical readings are provided.

---

## CONCLUSION

All five defects identified in the Claude technical audit have been resolved without breaking any existing API contract, without deleting any historical record, and without altering any frozen machine learning artifact. The full test suite of **42 tests (38 backend + 4 frontend)** passes with zero errors, confirming AutoGuard AI V2 is stable, mathematically consistent, and production-ready.
