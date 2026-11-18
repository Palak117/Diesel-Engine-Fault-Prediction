# AutoGuard AI V2 — Technical & Software Architecture Audit

**Auditor:** Claude (single-model audit; parts 1 & 3 of the audit prompt)
**Scope:** `c:\Users\PALAK\Desktop\AutoGuard_AI` — backend (`backend/`), frontend (`frontend/src`), tests, scripts, SQLite DB, deployment/security posture.
**Mode:** Read-only. **`data/autoguard_v2.db` was never opened for write.** DB analysis was done on a byte copy (`…/brain/<conv>/scratch/copy.db`); all runtime probes used a throw-away DB (`AUTOGUARD_DB_PATH` override → scratch dir).

> **Method & limits (read first)**
> - Every backend finding below tagged **[VERIFIED-RUNTIME]** was reproduced by calling the real FastAPI endpoint functions against a temp DB with the real frozen models (`scratch/probe2.py`, output in `scratch/probe2_out.txt`). Tagged **[VERIFIED-DB]** = observed in the DB copy. **[STATIC]** = from code reading only.
> - The sandbox blocks the loopback `socketpair` that asyncio needs (`TestClient`/pytest hang in `anyio` → `socket.accept`). **I therefore could not execute `pytest` or run the UI in a browser**; the test-suite statements below are static. `npm audit`/`pip-audit` could not run (no network).
> - Frontend was audited statically (all 5 views + `App.jsx` + `api/client.js` read; large presentational sections skimmed).
> - Model artifact SHA-256s match `tests/test_physical_mode_parity.py::FROZEN_HASHES` (verified) — no model drift.

---

## 0. Executive summary

| Severity | Count | Headline items |
|---|---|---|
| **Critical** | 4 | (C1) `/sensors/diagnose` physical mode crashes with `NameError`; (C2) physical-unit "calibration" is invented nominal mean/std presented as "calibrated"; (C3) physical forecasts are verified against z-scores → garbage MAE reported as "Verified"; (C4) `/monitoring/ingest` ignores `input_mode` → physical values stored as z-scores (already present in the production DB) |
| **High** | 9 | physical `/predict` self-includes current reading in temporal context; verify endpoint marks failed repairs `Resolved`; arbitrary maintenance status accepted; no authentication on destructive endpoints (`DELETE` readings, overwrite engines); duplicate open work orders (45 dup rows in prod DB) with no DB constraint; production DB polluted by test/audit engines (35/49); frontend stale-result races on engine switch (3 views); partial-physical UI path hits the crashing endpoint; importing `backend.main` mutates the production DB |
| **Medium** | 17 | see §2–§7 |
| **Low / Info** | 18 | see §2–§7 |

**Overall assessment:** The ML artifacts, the model-service layer and the work-order UX are coherent and the SQL layer is injection-safe (parameterised everywhere). But the **physical-measurement mode — the newest feature — is the weakest part of the system**: one endpoint is simply broken, the unit conversion is not backed by data, and three downstream consumers (forecast verification, ingest, sequence prediction) mishandle it. The persistence layer lacks constraints that its own business rules (dedupe, status workflow, ownership) rely on, and the API has zero access control. The test-suite contains at least one test that is stale relative to the code (and would fail), and the production DB shows signs of repeated test/scratch-script pollution.

---

## 1. Repository architecture

### 1.1 Layout (as found)
```
AutoGuard_AI/
  backend/            FastAPI app (main.py 986 L, database.py 1176 L, schemas.py 275 L, config.py, run_server.py, requirements.txt, README.md)
    services/         model_service.py (822), maintenance_engine.py, physical_units.py (678), sensor_diagnostics.py (1076)
  frontend/           Vite + React 19 (src/App.jsx, api/client.js, 8 components, app.css, App.test.jsx) + committed dist/
  src/                training / preprocessing / forecasting scripts; imported at runtime by backend via sys.path hack
  models/             fault_classification/*.joblib|json, forecasting/*.joblib   (no manifest/version file)
  artifacts/          metrics JSON/CSV/TXT consumed by API (/models/metrics, /sensors/presets)
  data/               autoguard_v2.db (4.5 MB, WAL), main_df_standardized.parquet (104 MB), processed/, test_tmp.db (stray)
  tests/              4 pytest modules (24 tests)
  scratch/            ~75 ad-hoc scripts/screenshots (362 KB)       scripts/  3 Playwright .cjs
  tmp_test/test.db, temp_test.db, catboost_info/, .vite/, .pytest_cache/, 18_FORECAST_24_INDEPENDENT_AUDIT.md   (root clutter)
```

### 1.2 Findings

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| A-01 | **High** | **No version control** (`.git` absent) and **no `.gitignore`**; no root `README`, no `Dockerfile`, no `.env.example`, no CI config. A 4.5 MB production DB, 104 MB parquet, joblib models and `__pycache__`/`catboost_info`/`.vite` all live in one unmanaged tree. No rollback path for code or models. | `Test-Path .git` → False |
| A-02 | **High** | **Module-level `app = create_app()` has import side effects**: `backend/main.py:985` constructs `DatabaseManager()` (→ `init_db()`: `executescript`, `ALTER TABLE` migrations, `INSERT OR IGNORE ENG-001`) **against `data/autoguard_v2.db`** and loads all three models, merely on `import backend.main`. Every test module does `from backend.main import create_app` (`tests/test_backend_api.py:16`, `test_controlled_fault_scenarios.py:30`, `test_input_modes.py:14`) so **running pytest touches the production DB** unless `AUTOGUARD_DB_PATH` is exported first (I had to set it). | `backend/main.py:41,985`; `backend/database.py:171-174` |
| A-03 | Medium | Runtime import hack: `model_service.py:38-43` inserts `src/` into `sys.path` and imports top-level packages named `classification`, `forecasting`, `preprocessing` (generic names, collision-prone; `src/classification` and `src/preprocessing` have no `__init__.py`). Also `sensor_diagnostics.py:431` lazily imports `preprocessing.feature_engineering_v2` inside a function. Training code and serving code are coupled in one tree; joblib pickles reference these module paths, so moving/renaming `src/` breaks model loading. | `model_service.py:38-43` |
| A-04 | Medium | **Dependency manifest incomplete/mis-scoped**: `backend/requirements.txt` (10 pins) omits `xgboost`, `catboost` (installed in env; used by `src/classification/train_*`/`tune_*`), `matplotlib`-style training deps; includes test tooling (`pytest`, `httpx`) in runtime set; no Python version pin (env is 3.10.11; pycache is cpython-310); no lock file/hashes for transitive deps; no separate dev/training requirements. Frontend has `package-lock.json` (good) but `playwright-core` (test-only) is in `devDependencies` correctly. | `backend/requirements.txt` |
| A-05 | Medium | **Root clutter / stray artefacts**: `temp_test.db`, `tmp_test/test.db`, `data/test_tmp.db`, `catboost_info/`, `.vite/`, `.pytest_cache/`, `frontend/dist/` (built bundle committed in tree), 75 files in `scratch/`, `18_FORECAST_24_INDEPENDENT_AUDIT.md`. | directory listing |
| A-06 | Medium | **Scratch scripts target production**: `scratch/audit_details.py:9`, `check_db.py:3`, `inspect_db_clean.py:3`, `verify_multi_engine_and_forecasting.py:127`, `verify_db_persistence.py:4` reference `data/autoguard_v2.db`; `scripts/verify_full_final_e2e.cjs:60-211` and many `scratch/*.py` POST to `127.0.0.1:8000` (whatever DB the live server uses). This is the probable origin of the pollution in §4 (35 of 49 engines are test/audit fixtures). | grep |
| A-07 | Medium | **No logging at all**: no `import logging` anywhere in `backend/`; no request/audit log, no error log, no slow-query/latency log. Failures only surface as HTTP bodies. For a maintenance system that persists work-orders this removes forensics. | grep `logging` → 0 hits |
| A-08 | Medium | **Duplicated logic / magic numbers**: residual-norm "healthy" threshold `2.78` hard-coded in `main.py:671` and `model_service.py:645`; `limit=9` vs `limit=4` history windows in `main.py:294` vs `:403`; physical-evaluation→sensor-status enrichment copy-pasted 3× (`main.py:139-151`, `:305-324`) ; the full `/predict` response dict is hand-copied twice (`main.py:338-375`, `:455-486`); catalog/doc strings state conflicting facts (`physical_units.py:9` "16 signals uncalibrated" vs conversion code, see C2; "10-class" vs "9-class MLP" in `model_service.py:691` vs `:719`). | cited lines |
| A-09 | Low | `assert` used as runtime guard (`main.py:268,399,744,764`; `model_service.py:147,202-203,388,420-422`) — stripped under `python -O`, yields 500 `AssertionError` otherwise. | grep |
| A-10 | Low | No response models: all endpoints return `dict[str, Any]`, so OpenAPI (`/docs`) documents requests only; frontend/back-end contract is implicit (root cause of several drift bugs below). | `main.py` signatures |
| A-11 | Low | `index.html` loads Google Fonts from CDN (no SRI, offline/air-gapped deployments render fallback fonts, third-party request on every load). | `frontend/index.html:11-14` |
| A-12 | Info | Docs: only `backend/README.md` (endpoint list; omits `/sensors/units`, `/forecast/*/verifications`, `/forecast/history`, `/maintenance/{id}/verify`, `DELETE /monitoring/{id}/readings`, `PATCH /engines`). No architecture/runbook/backup docs. | README vs `main.py` |
| A-13 | Info | Positives: clean separation `main` / `database` / `schemas` / `services`; Pydantic v2 validation with finite-number checks; SQL fully parameterised; frozen-model hash test; honest RUL (`supported=false`); explicit unsupported-sensor handling; consistent `/api/v1` prefix; sane default bind (`127.0.0.1`). | — |

### 1.3 Endpoint inventory (30 routes, `backend/main.py`)

| Method & path | Line | Notes |
|---|---|---|
| GET `/api/v1/health` | 80 | runs 9 COUNT queries + leaks absolute `database_path` |
| GET `/models/metrics`, `/sensors/schema`, `/sensors/units`, `/sensors/capabilities`, `/sensors/presets` | 100-218 | presets returns whole 140 KB sample file every call |
| POST `/sensors/diagnose` | 118 | **C1 crash in physical mode** |
| GET `/sensors/diagnostics/history` | 202 | |
| POST `/engines`, PATCH/GET `/engines/{id}`, GET `/engines` | 223-253 | POST is silent upsert/overwrite, always 201 |
| POST `/predict` | 258 | auto-creates engines; physical branch bugs H-01/H-08 |
| GET `/predictions/history`, `/predictions/{id}` | 488-510 | |
| POST `/monitoring/ingest` | 515 | **C4** |
| GET `/monitoring/{id}/stream`, DELETE `/monitoring/{id}/readings` | 556-586 | DELETE unauthenticated |
| GET `/digital-twin/{id}` | 588 | full ML inference per GET |
| GET `/maintenance`, PATCH `/maintenance/{id}`, POST `/maintenance/{id}/verify` | 604-736 | H-02/H-03 |
| GET `/forecast/requirements`, POST `/forecast`, GET `/forecast/history`, GET `/forecast/{id}/verifications` | 741-912 | **C3**; GET writes DB |
| GET/POST `/rul` | 914-928 | honest unsupported |
| GET `/analytics/summary`, `/analytics/report/{id}` | 933-980 | |

---

## 2. Critical & High findings (backend / services)

### C1 — `POST /api/v1/sensors/diagnose` in physical mode raises `NameError` **[VERIFIED-RUNTIME]**
- `backend/main.py:132` calls `diagnose_sensor_readings(...)`; that name is **not imported** (`main.py:33` imports only `build_sensor_capability_catalog`) and **not defined anywhere** in `backend/` (grep: single hit). 
- Probe: full 17-signal physical body and a partial `{EngRPM, MAP}` body both → `NameError: name 'diagnose_sensor_readings' is not defined` (HTTP 500 in production).
- Collateral: the frontend routes **every incomplete physical-mode submission** here (`DiagnosticWorkbench.jsx:303-312`), so the "partial physical check" flow is dead. `tests/test_input_modes.py:217-254` (`test_physical_mode_sensor_diagnose_and_plausibility`) asserts the *older* contract (`full_ml_prediction_ran is False`, `converted_signals == {"EGR_position_desired": 40.0}`) and cannot pass against the current code even if the NameError were fixed → **stale test**.
- Even if the name existed, the branch hard-codes `"full_ml_prediction_ran": True`, `"conversion_status": "calibrated"`, `"All 17 signals converted"` (`main.py:156-158`) regardless of how many signals were supplied.
- **Fix:** convert with `convert_and_audit_inputs`, then call `ml.diagnose_sensors_flexible(provided_signals=audit["converted_signals"] padded with None, …)` (handles partial & full), derive flags from the actual result, and update/replace the stale test.

### C2 — Physical "calibration" is fabricated nominal data, and the code contradicts itself **[STATIC + VERIFIED-RUNTIME]**
- `physical_units.py:44-62` `DIESEL_PHYSICAL_CALIBRATION` supplies invented "nominal" `mean/std` for 16 signals (e.g. `EngRPM 2000±650`, `HPCInPrs 98±2.5`). The dataset is already Healthy-standardised with **undisclosed** μ/σ (the module's own docstring `physical_units.py:6-11` and every catalog entry say so: `calibration_status: "unsupported_uncalibrated"`, `is_convertible_for_ml: False`, `allow_guessed_conversions: False` at `:426`, `"uncalibrated_signals": []`).
- `convert_and_audit_inputs` ignores the catalog flags: `physical_units.py:531` `if spec["is_convertible_for_ml"] or sig in DIESEL_PHYSICAL_CALIBRATION:` converts anyway and labels it `"calibrated"` (`:540`). Output is clipped to ±20 (`:539`), masking mis-scaling.
- UI and API then assert this as fact: `main.py:158` "calibrated automotive diesel baseline parameters", `DiagnosticWorkbench.jsx:494` and badge `:615-624` ("Calibrated" for 16 signals, while the same file's `PHYSICAL_UNITS_CONFIG` says `isVerified:false`), `PhysicalMeasurementAuditCard`, `/sensors/units` payload (`supported_input_modes[1].support_notice` still says only EGR is verified).
- The parity tests (`tests/test_physical_mode_parity.py`) cannot validate this: physical inputs are generated from the same table (z→phys→z round-trip is circular).
- **Impact:** a technician entering true bench values gets ML verdicts/work-orders based on guessed scaling, labelled "calibrated". For a safety-adjacent maintenance tool this is a correctness *and* honesty defect.
- **Fix:** either (a) obtain the real dataset μ/σ (the raw parquet `data/main_df_standardized.parquet` is already standardised, so go to the source dataset) and store them with provenance, or (b) revert to "uncalibrated → refuse ML / audit-only". Align catalog, docs, UI badges, and tests to one truth; never present user-visible "Calibrated" without provenance.

### C3 — Forecast verification compares physical-unit forecasts to z-scores and reports "Verified" **[VERIFIED-RUNTIME + VERIFIED-DB]**
- `main.py:833-846` stores physical-mode forecasts in `forecasts.forecasts_json` **in engineering units** (`phys_forecasts`). `database.py:837-856` (`evaluate_and_record_forecast_verifications`) compares them with `sensor_readings.signals_json`, which for physical readings holds **converted z-scores** (`main.py:281`).
- Probe: predicted `EngRPM 2050.83` vs actual `0.1538` → error `-2050.68`, row stored with `status="Verified"`, MAE in the thousands. (DB copy: forecasts 20 & 21, `ENG-PHYS-FC`, are in this class; they are currently "Awaiting" only because no later readings exist.)
- Related defects in the same function: matching is by **string comparison of ISO timestamps** (`:815`, `:821`) over mixed formats (`...Z`, `....000Z`, `+00:00` — DB has all three: 172 `Z`, 13 `.000Z`, rest `+00:00`) ; "subsequent" readings come from *all* modes/sources, including benchmark/preset and other-mode rows; demo `sequence` forecasts with arbitrary `recorded_at` are verified against real engine telemetry (`source="submitted_demo_sequence"`, `main.py:800`); O(forecasts × readings) in-memory recompute on every call; **a GET that writes** (see M-07).
- **Fix:** store both `standardized_forecasts` and physical in the forecast row; verify only on the same `input_mode`, same engine, `reading_ids` ordering (not text timestamps), exclude benchmark/demo; make verification a POST/background job.

### C4 — `/monitoring/ingest` ignores `input_mode`; physical data is stored as z-scores **[VERIFIED-RUNTIME + VERIFIED-DB]**
- `main.py:519-527` always inserts with the default `input_mode="standardized_zscore"` and `signals=item.to_signal_dict()` (raw values). `SensorReadingInput.input_mode` (`schemas.py:82`) is accepted then dropped.
- Probe: reading flagged `physical_measurement` with `EngRPM=2000` → stored `input_mode=standardized_zscore`, `signals.EngRPM=2000.0`.
- **Already happened in production data:** DB copy `sensor_readings.id=451`, `ENG-001`, `source=batch_import`, `input_mode=standardized_zscore`, `TempEGR=457.1, EngRPM=2921.9, EngTq=434.2…` (physical values mislabeled as z-scores) on the **default engine**, contaminating its z-score history, rolling context, Digital Twin, and forecast input. The UI paths that feed this: `ForecastView.jsx:174-197` and `DigitalTwinView.jsx:159-189` (no mode selector; no `input_mode` field; `validateBatchRows` only checks "is finite", `DigitalTwinView.jsx:29-55`).
- The same hole exists in `/predict` for **sequences**: only `req.reading.input_mode` is inspected for the effective mode (`main.py:262-264`); a `sequence` of physical-flagged items under the default top-level mode is treated as z-scores. Probe: 3 physical rows → HTTP 200, `input_mode=standardized_zscore`, `health_residual_norm=1925.05` (garbage) with only a range warning.
- Same for `/sensors/diagnose` when `reading.input_mode=physical_measurement` but top-level `input_mode` omitted: `main.py:120` `req.input_mode or …` is always truthy (schema default), so the reading-level flag is silently ignored (probe 1b → processed as `standardized_zscore`).
- **Fix:** one resolver `resolve_input_mode(top_level, items)` that rejects mixed/conflicting modes with 422; make `IngestRequest` carry `input_mode` and convert physical rows exactly like `/predict`; add a data-quality guard (reject |z|>~20 for z-mode rows or require explicit override); add a migration/report to quarantine existing mislabeled rows (id 451).

### H-01 — Physical `/predict` double-counts the current reading in temporal context **[VERIFIED-RUNTIME]**
- `main.py:278-290` inserts the current reading **before** `get_recent_readings(…, limit=4, input_mode="physical_measurement")` at `:294`, so the just-saved row is in `context_rows_phys` and is then appended again as `latest_signals` (`:297-299`). The z-score path does it in the right order (context at `:403`, insert at `:407`).
- Probe: first physical prediction on a new engine reports `temporal_context_rows=2` (z-mode: 1). Effect: rolling-std/diff features collapse toward 0, and results differ between `save_to_history` true/false — contradicting the claimed "parity". Also limit 4 (physical) vs 9 (z-mode).
- **Fix:** fetch context first (or exclude `reading_id`), use the same window constant.

### H-02 — Failed repair verification still marks the work-order `Resolved`; any status string accepted **[VERIFIED-RUNTIME]**
- `schemas.py:270-273` `MaintenanceVerifyRequest.status: str = "Resolved"` (unconstrained; docstring says Resolved/In Progress). `main.py:722-730` passes it straight to `record_maintenance_verification`, independent of `verdict`.
- Probe: re-submitting the *same faulty reading* → verdict `Verification Failed - Residual Anomaly Still Present` yet `record.status == "Resolved"` and `resolved_at` set; `status="Banana"` is persisted verbatim (breaks analytics `maintenance_by_status`, the UI filter, and the "open count" semantics).
- Other verify gaps: no check that the ticket is still open/not already verified (idempotency), no engine-ownership constraint on the verification reading, thresholds hard-coded (`main.py:671`), verification only in z-score mode (UI `HistoryMaintenanceView.jsx:156-192` requires 17 z-scores), reading+prediction are persisted before the verdict in separate transactions (`:639-663`).
- **Fix:** `Literal["Resolved","In Progress"]`; if verdict is Failed, force `In Progress`/keep Open; one transaction; reject re-verification of closed tickets (or version it).

### H-03 — Maintenance status workflow is unenforced / inconsistent
- `database.py:644-655` `update_maintenance`: no transition rules; re-opening (`Resolved→Open`) **keeps the old `resolved_at`** (probe 5c). No `CHECK(status IN (...))` on the table (`database.py:101`), so DB accepts any text.
- **Fix:** table `CHECK`, transition matrix, clear/append `resolved_at` history (audit trail table).

### H-04 — No authentication/authorisation; destructive endpoints are open **[VERIFIED-RUNTIME]**
- No auth dependency exists. `DELETE /api/v1/monitoring/{id}/readings` (`main.py:576-586`) wipes all readings (probe: 2 rows deleted, no confirmation/token); `POST /engines` silently **overwrites** an existing engine's name/model/location/notes (probe 6b) and returns 201; `PATCH /maintenance/{id}` / `/verify` can close any work-order. CORS is `allow_origins=["*"]` **with** `allow_credentials=True` (`main.py:65-71`, confirmed in middleware kwargs) — an invalid/unsafe combination (browsers reject `*` with credentials; Starlette reflects Origin for credentialed requests), and it allows any web page the operator visits to call the API on `127.0.0.1:8000` (CSRF-style drive-by against localhost). `/docs` and `/openapi.json` are exposed.
- **Fix:** API-key/OAuth dependency for all mutating routes; explicit CORS allow-list from env; drop `allow_credentials`; soft-delete + audit log for clears; disable docs in prod.

### H-05 — Duplicate open work-orders; dedupe is advisory only **[VERIFIED-DB]**
- `database.py:505-535` dedupes via SELECT-then-INSERT without a unique constraint or `BEGIN IMMEDIATE`. DB copy: **55 of 57** work-orders are `Open`; `GROUP BY engine_id, fault_category HAVING c>1` → 10 groups, e.g. `ENG-002 / MAFLowDrift_70` = **12** open, `ENG-001 / MAFLowDrift_70` = 6, `ENG-TEST` = 8. (Likely created before the dedupe code, but nothing prevents a recurrence, and two concurrent requests will still double-insert.) Also the dedupe overwrites `priority` of the existing ticket (`:520`) so a later milder prediction can *downgrade* an open ticket, and 'Healthy' category tickets exist (`ENG-VERIFY-101`, Medium).
- **Fix:** `CREATE UNIQUE INDEX … ON maintenance_records(engine_id, fault_category) WHERE status IN ('Open','In Progress')`, `max()` priority on merge, one-off cleanup migration.

### H-06 — Production DB polluted by fixtures **[VERIFIED-DB]**
- 49 engines; 35 match test/audit patterns (`ENG-AUDIT-*` ×17 incl. case-variant duplicates `scenario_a_healthy` vs `SCENARIO_A_HEALTHY`, `ENG-REJECT-*`, `ENG-ACCEPT-*`, `ENG-CLEAN-*`, `ENG-TEST*`, …). `engine_id` is case-sensitive so 16 engines are case-collisions of each other. Every engine appears in the UI selector (`App.jsx:269-273`, no search/paging). Fleet analytics (`fleet_classification`, `total_engines`) are skewed. `engines.classification` exists but test fixtures are all `Operational`.
- **Fix:** separate test DB per run (enforce in `conftest.py`, forbid default path under pytest), purge fixtures, `COLLATE NOCASE`/normalise IDs.

### H-07 — Importing `backend.main` mutates the production DB — see **A-02**.

### H-08 — Sequence/physical handling in `/predict` only keeps the last element (physical)
- `main.py:267` `latest_item = req.sequence[-1] if req.sequence else req.reading`: in physical mode earlier sequence items are discarded and neither saved nor used as context, while the response claims `temporal_context_rows = len(context_rows_phys)+1` from DB history. Contrast with z-score mode (`:377-396`) which saves/uses the entire sequence. Behavioural asymmetry, undocumented.

### H-09 — Frontend routes partial physical input to the broken endpoint — see **C1** (`DiagnosticWorkbench.jsx:303-313`). The response shape of `/sensors/diagnose` is then stored via `setPredictionResult(res)` (not `setPartialResult`), so even after C1 is fixed the UI would render a diagnose payload through the prediction renderer.

---

## 3. Medium / Low findings (backend, DB, services)

| ID | Sev | Location | Finding |
|---|---|---|---|
| M-01 | Med | `main.py:260` | `db.ensure_engine(req.engine_id)` runs **before** `save_to_history` is checked → typos auto-register engines even for "don't save" calls (probe 6). Same for `/monitoring/ingest:517`, `/sensors/diagnose` (via `insert_sensor_diagnostic_run:971`), `verify:633`, `/forecast` (insert). There is no engine-existence check on write paths → "engine ownership" is implicit string equality, not enforced. |
| M-02 | Med | `schemas.py:85,127-141,153` | **No size bounds**: `PredictRequest.sequence` has no `max_length` (100 000 rows accepted by schema, probe 7e; 150 rows = 0.15 s); `auxiliary_telemetry`/extra fields unbounded and persisted verbatim (300 KB accepted, probe 7c); `recorded_at` accepts date-only strings and any year (`schemas.py:89-98`); `source` free text (`max_length=32`) used in analytics. DoS and DB-bloat vector. |
| M-03 | Med | `database.py:404-443` | "Recent readings" ordered by **insertion `id`**, not `recorded_at` (30 out-of-order pairs in DB copy). Forecast/diagnosis windows documented as "chronological" are insertion-ordered; back-filled data corrupts rolling features. |
| M-04 | Med | `main.py:132-136`,`:184-185`,`:294-295`,`:403` | Context rows include benchmark/preset/demo-source readings (only `/forecast` passes `exclude_benchmark`). Cross-contamination between test data and real telemetry on the same engine. |
| M-05 | Med | `database.py:176-188` + all writers | Multi-statement workflows are **not atomic**: `/predict` = insert reading (commit) → predict → insert prediction (commit); a failure in `predict_with_context` leaves an orphan reading (DB copy: 46 predictions have `reading_id NULL`; 1 maintenance record references a deleted `verification_reading_id`). `/monitoring/ingest` commits each of ≤500 rows separately. Python `sqlite3` default (deferred) transactions → SELECT-then-INSERT races (H-05). |
| M-06 | Med | `database.py:964-968` | `clear_engine_history` deletes readings but not dependent artefacts → `predictions.reading_id` → NULL (FK SET NULL), `forecasts.reading_ids_json` and `maintenance_records.verification_reading_id` become dangling (no FK on those). |
| M-07 | Med | `main.py:902-912` | `GET /forecast/{id}/verifications` **writes** (INSERT/UPDATE `forecast_verifications`); the frontend calls it on every tab activation and engine change (`ForecastView.jsx:87`), so merely viewing causes DB writes; idempotency relies on app logic (no `UNIQUE(forecast_id)`). |
| M-08 | Med | `main.py:588-599`, `model_service.py:467-537` | Digital-twin GET runs full dual-model inference + sensor diagnostics each call (not cached); also mixes `input_mode`s and benchmark sources in the 10-row window. |
| M-09 | Med | `main.py:73-75` | Global `ValueError → 422` handler returns `str(exc)` for **any** ValueError raised anywhere (incl. numpy/pandas/sklearn internals, e.g. probe 7 returned a library message); real server bugs are masked as client errors and internals leak. |
| M-10 | Med | `database.py` schema | Missing indexes: `forecasts(engine_id,id)` (query plan: `SCAN forecasts`), `sensor_diagnostic_runs(engine_id,id)`, `maintenance_records(prediction_id)`, `predictions(condition)` (`SCAN predictions`), `forecast_verifications(forecast_id)`, `sensor_readings(engine_id,input_mode,id)`. Fine at 316 rows; will degrade. |
| M-11 | Med | `database.py:28-165` | **No schema version / migration framework**: ad-hoc `ALTER TABLE` per boot (`:190-232`), `PRAGMA user_version = 0`. `PRAGMA foreign_keys` inside `executescript` is a no-op (connection-level pragma at `:181` is what works — fine but misleading). Columns added by ALTER (`verification_reading_id`, `verification_prediction_id`) carry **no FK**. No CHECK constraints (`status`, `priority`, `condition`, `input_mode`, `classification` all free text). |
| M-12 | Med | `database.py:288`,`:317-318` | Invalid `classification` is silently coerced to "Operational" (schemas already restrict via `Literal`, so dead/lenient path). `update_engine` ignores `None` so fields can never be cleared. `POST /engines` upsert overwrites with defaults (`name`, etc.). |
| M-13 | Med | `main.py:107`,`:211-218` | `/sensors/presets` serves ~140 KB each call and is fetched at every app load (`App.jsx:65-72`) together with 5 other calls; `/models/metrics` re-reads/parses JSON/CSV from disk each call (`model_service.py:780-791`). Cache. |
| M-14 | Med | `config.py:24-28`, `main.py:92` | DB path comes from env (good) but there is no config for CORS, log level, auth, model dir, port; `/health` exposes the absolute DB path (info disclosure). |
| M-15 | Med | `model_service.py:133-135` | `joblib.load` (pickle) of model files with **no runtime integrity check** (hash test exists only in the test-suite). Anyone with write access to `models/` gets code execution at startup. Trusted-artifact assumption should be enforced (verify SHA-256 manifest at load, ship `MODEL_MANIFEST.json`). |
| M-16 | Med | `main.py:415-420`, `database.py:445-501` | `insert_prediction_and_maintenance` overwrites `engines.status` from the *latest* prediction, so one benchmark/demo prediction flips the engine's displayed health. |
| M-17 | Med | `database.py:1082-1155` | Analytics: 11 sequential COUNT queries per call, f-string-built `WHERE` (safe — only fixed fragments are interpolated — but fragile); fault distribution includes `Healthy`; fleet counts include fixtures (H-06). |
| L-01 | Low | `main.py:944-980` | `report/{id}` pulls `limit=25`/20/10 recents but doesn't paginate; includes full twin inference. |
| L-02 | Low | `database.py:24` | Timestamps are Python `isoformat()` (`+00:00`) while client-supplied `recorded_at` keeps client format (`Z`, `.000Z`) → text-comparisons and `ORDER BY` on timestamps are unreliable (see C3). Normalise to UTC `Z` with fixed precision at ingest. |
| L-03 | Low | `main.py:556-574` | `input_mode` query param on stream not validated (any string → empty result). |
| L-04 | Low | `main.py:254`+ path params | `engine_id` path params aren't pattern-validated (only body models are). Harmless for SQL (parameterised) but inconsistent 404 vs 422. |
| L-05 | Low | `backend/run_server.py:23` | `--reload` and CLI host are exposed; no `--workers`, no graceful-shutdown/lifespan cleanup; models loaded once per process (a multi-worker deploy loads N copies; WAL handles concurrency but connection-per-call). |
| L-06 | Low | `database.py:178` | New SQLite connection per call, `check_same_thread=False`, no `busy_timeout` PRAGMA (uses `timeout=15`) and no `synchronous=NORMAL`; fine for single-user, wasteful under load. |
| L-07 | Low | `model_service.py:239`, `main.py:363` | Warning text duplication between audit and model range warnings ("exceeded training z-score bounds" shown for physical mode where it means something different). |
| L-08 | Low | `schemas.py:33-47` | `UNSUPPORTED_TELEMETRY_KEYS` defined but unused (dead code). `PartialSensorInput`/`SensorReadingInput` duplicate validators. |
| L-09 | Low | `main.py:1-33` | Unused imports/locals: `Path` only used in signature; `REQUIRED_SIGNALS` fine. (No flake8/ruff config → no lint gate.) |
| L-10 | Low | `src/**` | ~20 training/diagnostic scripts with `print` debugging, v1+v2 duplicates (`clean_data.py`/`clean_data_v2.py`, `train_fault_model.py`, …) kept beside serving code; `src/classification/__pycache__` only has 3 pyc (partial). |

---

## 4. Database audit (read-only analysis of a copy; SQLite 3.40.1)

| Check | Result |
|---|---|
| `PRAGMA integrity_check` | `ok` |
| `PRAGMA foreign_key_check` | no violations |
| `journal_mode` | `wal`; no `-wal`/`-shm` files left next to the DB (clean checkpoint) |
| Row counts | engines 49, sensor_readings 316, predictions 113, maintenance_records 57, forecasts 24, forecast_verifications 18, sensor_diagnostic_runs 5 |
| Tables/FKs | `sensor_readings`, `predictions`, `forecasts`, `sensor_diagnostic_runs`, `forecast_verifications`, `maintenance_records` all FK → `engines(engine_id) ON DELETE CASCADE`; `predictions.reading_id` SET NULL; `maintenance_records.prediction_id` SET NULL; `forecast_verifications.forecast_id` CASCADE. Engine ownership is therefore *structurally* enforced for reads of child rows by `engine_id`, but **not** for cross-row references (a verification reading/prediction id can belong to a different engine; no composite FK). |
| Engine ownership of data | All child rows resolve to an existing engine (fk_check clean). Case-variant IDs create 16 near-duplicate engines (H-06). |
| Reading history | 316 readings: mix of `standardized_zscore` / `physical_measurement` per engine; **1 physical-valued row stored as z-score** (id 451, C4). 43 groups of identical `(engine, signals_json)` duplicates and 6 groups of identical `(engine, recorded_at)` — no uniqueness/idempotency key on ingest, so retries duplicate data. 30 insertion-vs-timestamp inversions. `recorded_at` range 2026-05-01 … 2026-11-13. Timestamp formats: `Z` (172), `.000Z` (13), `…+00:00` (rest). |
| Predictions | 113 rows, 46 with `reading_id NULL` (cleared/unsaved readings). Modes split physical/z correctly in `predictions.input_mode`. |
| Work orders | 57: 55 Open, 1 In Progress, 1 Resolved (`id 14`, `Verified Restored`, but its `verification_reading_id=194` no longer exists → orphan ref, M-06). 10 duplicate open (engine, category) groups (H-05). No `status`/`priority` CHECK. `resolved_at` consistent for the closed rows. |
| Forecasts | 24 forecasts (22 z-mode, 2 `stored_engine_physical_history`). 55 stored `reading_ids` – 0 dangling today. 18 verifications: 15 "Verified", 3 "Awaiting…". Physical forecasts are not verifiable correctly (C3). |
| Repair verification | `verification_comparison_json` stored; only 1 verified record in data. Logic defects H-02. |
| Duplicate handling | Work-orders: app-level only; readings/predictions/forecasts: none. |
| Indexes | 4 explicit + autoindex; gaps listed in M-10. |
| Backup / recovery | **None**: no backup script, no `.backup`/VACUUM INTO routine, no retention, WAL files not part of any procedure, DB lives next to scratch scripts that open it. |
| Transactions | Per-call connection with commit on exit; multi-step flows not atomic (M-05). |

**Never-modify rule:** respected — only `Copy-Item` (read) was performed on `data/autoguard_v2.db`. File mtime unchanged (`13-11-2026 19:18:54`).

---

## 5. Deployment & security audit

| ID | Sev | Finding |
|---|---|---|
| S-01 | **High** | No authN/authZ anywhere (H-04). Mutating & destructive endpoints are anonymous. |
| S-02 | **High** | CORS `*` + `allow_credentials=True` (`main.py:65-71`): unsafe/invalid; permits drive-by calls from any origin to a service bound on localhost. Replace with an explicit env allow-list; no credentials. |
| S-03 | Med | No request-size or rate limiting; unbounded `sequence`, `auxiliary_telemetry`, `readings≤500`×unbounded extras (M-02). A single POST can bloat the SQLite file or block the worker (sync endpoints run in the default 40-thread pool, model inference holds the GIL). |
| S-04 | Med | Information disclosure: `/health.database_path` absolute path; `ValueError` messages echoed (M-09); `/docs`+`/openapi.json` enabled; 500s from `NameError` etc. return generic "Internal Server Error" but are not logged. |
| S-05 | Med | **SQL injection: none found.** All values are bound parameters (`database.py`); the only f-strings interpolate fixed column lists/WHERE fragments (`:326`, `:422`, `:585`, `:629`, `:1090`). `UPDATE engines SET {cols}` uses a whitelisted key set (`:312`). Probe with `' OR 1=1--` returned 0 rows. |
| S-06 | Low | **File upload / path traversal: none server-side** (no `UploadFile`/`File(...)`, no user-controlled paths; `config.py` paths are constants). Frontend reads local files with `FileReader` (`DigitalTwinView.jsx:144-157`) with no size/type cap and a naive CSV parser (`:12-27`, breaks on quoted commas, mutates rows in `validateBatchRows:35-37`). |
| S-07 | Med | Pickle/joblib model loading without integrity enforcement (M-15). Dependency pins exist but no hash-locked install, no `pip-audit`/`npm audit` in the process; `fastapi 0.116.1`/`starlette 0.47.3`/`uvicorn 0.35` are pinned (check current advisories before release). |
| S-08 | Low | Secrets: **none found** in `backend/`, `frontend/src`, `scripts/` (grep for key/secret/password/token → only `allow_credentials`). No `.env` usage except `AUTOGUARD_DB_PATH`, `VITE_API_BASE`, `VITE_PROXY_TARGET`, `VITE_PORT`. |
| S-09 | Low | Debug mode: `uvicorn.run(..., reload=args.reload)` is opt-in (default off); FastAPI `debug` not set. Default bind `127.0.0.1` is good; no TLS/proxy guidance or security headers. |
| S-10 | Low | Frontend: no `dangerouslySetInnerHTML`/`innerHTML` found (React escaping holds); all fetches same-origin via `/api/v1` proxy; no CSP; Google-Fonts third-party load (A-11). |
| S-11 | Med | Backup/recovery & audit trail absent (see §4); `DELETE`/overwrite endpoints have no soft-delete or change log. |
| S-12 | Info | Env config: only DB path is configurable server-side (M-14). |

---

## 6. Frontend audit (all five modules)

Files: `frontend/src/App.jsx`, `api/client.js`, `components/{DiagnosticWorkbench,ForecastView,DigitalTwinView,HistoryMaintenanceView,AnalyticsAuditView,SensorDiagnosticsSection,PhysicalMeasurementAuditCard,ModelPerformanceSection,Charts}.jsx`, `styles/app.css`, `App.test.jsx`.

### 6.1 Cross-cutting (App shell & client)

| ID | Sev | Location | Finding |
|---|---|---|---|
| F-01 | **High** | `ForecastView.jsx:76-103,133-150`; `DigitalTwinView.jsx:74-103`; `HistoryMaintenanceView.jsx:56-105`; `AnalyticsAuditView.jsx:14-28`; `DiagnosticWorkbench.jsx:265-377` | **Stale-result races on engine switch.** There is no `AbortController` anywhere. Only `ForecastView` has a ref guard, and it is itself flawed: `refreshEngineState(engineArg)` sets `latestEngineRef.current = engineToFetch` (`:80`) and `runProductionForecast` calls `refreshEngineState()` with the *closure's* (old) engine after `await` (`:144`) → switching ENG-A→ENG-B mid-forecast makes the ref point back to A, B's panel is filled with A's stream/history, and `setResult(res)` (`:143`) shows A's forecast under B (no guard). `DigitalTwinView.refresh`, `HistoryMaintenanceView.loadEngineHistories`, `AnalyticsAuditView.refresh` and `DiagnosticWorkbench.handleRunSubmit` have no sequence/engine guard at all: a slow response for the previous engine overwrites the new engine's state (DiagnosticWorkbench clears results on engine change at `:158-162` but an in-flight request resolves *after* the clear). |
| F-02 | Med | `App.jsx:314-359` | All five views are mounted permanently (`display:none` toggle). Good for **tab persistence** (state, forms and results survive tab switches), but every view fires its own fetches on app load/engine change *while hidden* (Digital Twin inference, `GET /forecast/*/verifications` which writes — M-07, history, analytics): ≥12 requests per engine switch; each view also fetches on `[selectedEngineId]` **and** `[isActive]` → double fetch on first mount. |
| F-03 | Med | `HistoryMaintenanceView.jsx:101-105` | Effect deps include `isActive` and `refreshTick`; `loadEngineHistories` **rebuilds `draftEdits` from server data** (`:86-93`) → unsaved technician notes/status edits are discarded whenever the tab is re-activated or any other view bumps `refreshTick`. Data-loss UX bug. |
| F-04 | Med | `App.jsx:62-88` | One `Promise.all` for 6 bootstrap calls; any single failure (e.g. `/models/metrics` JSON missing) shows "Backend unreachable" and leaves schema/presets/engines empty. `refreshHeaderCounts` (`:90-99`) swallows errors, so the header keeps showing "API vX Online" after the backend dies; there is no polling or offline indicator. |
| F-05 | Med | `App.jsx:39-41,74-78,274` | If the persisted `autoguard_selected_engine_id` no longer exists and list is empty, UI keeps querying a non-existent `ENG-001` fallback; engine selector has no search/pagination for 49+ engines, no way to hide fixtures/Archived. |
| F-06 | Med | `api/client.js:3-10` | `...options` is spread **after** the merged `headers` object, so any call passing `options.headers` would drop `Content-Type` (latent). No timeout, no `AbortSignal` plumbing (root of F-01), no retry/idempotency keys; non-JSON error bodies surface as raw text/`HTTP 500`. Query strings for `getMonitoringStream` not built via `URLSearchParams` (`:81-84`). |
| F-07 | Low | `App.jsx:364-438` | Register-engine modal: no `role="dialog"`/`aria-modal`, no focus trap, no Escape handling, no client-side pattern check for `engine_id` (backend regex `^[A-Za-z0-9_\-\.]{1,64}$` → raw 422 string shown); labels not bound to inputs (`htmlFor`/`id`). Same label pattern repeated in other forms. |
| F-08 | Low | `index.html`, `app.css` | Responsive: media queries exist (`app.css:208,266,272,561`), `.table-wrap{overflow-x:auto}`; sidebar collapses to drawer (`App.jsx:147-190`). Layout reasonable; wide sensor tables rely on horizontal scroll (not verified visually). |
| F-09 | Low | `frontend/package.json` | Only 3 runtime deps (react 19, react-dom, lucide-react) — small attack surface. No ESLint/Prettier/TypeScript; 5 `eslint-disable react-hooks/exhaustive-deps` directives mask the stale-closure bugs above (`App.jsx:103`, `ForecastView.jsx:111,118`, `DigitalTwinView.jsx:95,102`, `HistoryMaintenanceView.jsx:104`, `AnalyticsAuditView.jsx:27`). |
| F-10 | Low | `App.test.jsx` | 4 tests, all against a **fully mocked** `./api/client` (`:8`): no contract test against the real API shapes (which is why C1/C4 shipped), no tests for physical mode, partial-physical, mode switching races, JSON import, verify flow, or error states. |

### 6.2 Module A — Diagnostic Workbench (`DiagnosticWorkbench.jsx`)

| ID | Sev | Finding |
|---|---|---|
| FA-1 | **Critical (via C1)** | Physical mode + any blank signal → `api.diagnoseSensors` (`:303-312`) → backend `NameError` → generic error banner; result would also be put into `predictionResult` (`:315`) instead of `partialResult`. |
| FA-2 | High | **Misleading "Calibrated" badges** for 16 physical inputs (`:615-624`) and text "calibrated automotive diesel baseline parameters" (`:494`) while `PHYSICAL_UNITS_CONFIG.isVerified=false` for those signals (`:68-84`) — see C2. |
| FA-3 | Med | `applyRawJsonSequence` (`:241-263`): accepts any JSON, sets `sequenceRows` to raw objects; in z-mode the submit path maps `Number(r[sig])` (`:337-342`) → `NaN` → serialised as `null` → backend 422 for rows with a missing/aliased signal (`ExPrs`); physical mode ignores `sequenceRows` entirely (`:290-319`) yet the UI says "Loaded N chronological steps". No element-type validation (`latest[sig]` throws on `null`). |
| FA-4 | Med | `sequenceRows` is never cleared on mode switch (`handleModeSwitch:169-174`) nor when the user edits fields (`handleSignalChange:194-201` only changes the tag to `manual_workbench`), so manually edited values are merged with a stale 14-row preset and saved under a "manual" source tag when "save" is on. |
| FA-5 | Med | Stale result after engine switch while request in flight (F-01). `setTimeout(..., 4000)` in `handleClearHistory:125` is never cleared on unmount. |
| FA-6 | Med | `handleClearHistory:117-131` wipes **both modes'** readings for the engine with only a `window.confirm`; button sits beside the Save toggle. Backend has no auth/undo (H-04). |
| FA-7 | Low | Form validation: `type="number"` + `noValidate`; blank = "Not Provided" (good, never zero-filled); non-finite check exists (`:279`); no range check for physical units (backend only warns), no per-field error display (single banner). Loading state disables submit (`:708`); empty-state card present (`:717-732`); `key={i}` index keys used in lists (`:742,800,1003,…`) — harmless (static lists). |
| FA-8 | Info | Positives: results cleared on engine/mode change (`:158-174`), explicit partial vs full pipeline, benchmark presets default to `save_to_history=false` (`:184`), result sections gated on data presence. |

### 6.3 Module B — Future Forecasting (`ForecastView.jsx`)

| ID | Sev | Finding |
|---|---|---|
| FB-1 | High | Engine-switch race and ref corruption (F-01, `:76-103,133-150`). |
| FB-2 | High | Import-JSON helper (`:174-197`) ingests with **no `input_mode`** → physical numbers become mislabeled z-score rows (C4's UI source). The panel shows only when history < 5, in either mode. |
| FB-3 | Med | Physical-mode "Verified" accuracy table (`:790-860`) displays the corrupted physical-vs-z comparison from C3 (MAE ≈ thousands). |
| FB-4 | Med | `refreshEngineState` calls the **mutating GET** verifications endpoint on every refresh/tab activation (`:83-88`), and swallows its failure (`.catch(() => ({verifications: []}))`) → silent empty verification list. |
| FB-5 | Low | `runDemoPresetForecast` ignores the selected mode and never sets `input_mode` (backend defaults to z-score; presets are z-score so OK) but result renders under a physical header if the toggle is physical. `toFixed` on possibly-missing values uses optional chaining inconsistently (`:822-860` `hData.mae?.toFixed` renders `undefined`→blank). |
| FB-6 | Info | Positive: strict 5-reading gate with clear empty/insufficient state (`:276-303`), mode-specific stream fetch, benchmark/demo isolation (`save_to_history:false`). |

### 6.4 Module C — Digital Twin & Stream (`DigitalTwinView.jsx`)

| ID | Sev | Finding |
|---|---|---|
| FC-1 | High | Batch ingest (`:159-189`) has the same mode blindness as FB-2 and sets `run_prediction_on_latest: true`; combined with C4, uploading a physical-unit CSV produces persisted nonsense predictions + auto-created work-orders. `validateBatchRows` (`:29-55`) validates only finiteness/presence and mutates input rows (`:35-37`). |
| FC-2 | Med | `refresh()` (`:74-90`) has no stale guard (F-01); both effects fire on mount. Twin recomputed with full inference on every refresh (M-08). |
| FC-3 | Low | CSV parser (`:12-27`) naive split on `,` (no quoted fields/BOM/semicolon locale), no row/size cap; `FileReader` loads entire file into state/textarea. Table display hard-codes 8 columns with `?? 0` defaults (`:575-582`) → missing values render as `0.000` (misleading). |
| FC-4 | Info | Positives: honest "software twin / no ECU" limitation banners, stream audit warnings surfaced, loading/error/empty handled. |

### 6.5 Module D — History & Maintenance (`HistoryMaintenanceView.jsx`)

| ID | Sev | Finding |
|---|---|---|
| FD-1 | High | Unsaved edit loss (F-03) and no stale guard (F-01); filters re-fetch four endpoints each change. |
| FD-2 | High | Verification drawer defaults `verifyStatus='Resolved'` (`:48,131`) and submits it with every verification (`:179-183`); combined with H-02 a **failed** repair closes the ticket by default. UI requires 17 z-scores only (`:174-178`) — no physical-mode verification even though most "manual" readings in the DB are physical. |
| FD-3 | Med | No pagination UI: lists capped at 50 (`limit: 50`) while totals are fetched (`maintTotal`, `predTotal`) — data beyond 50 is unreachable. `readingRows` view limited to 30 and 6 columns (`:743-748`, `?? 0` default). |
| FD-4 | Low | `openPredDetail` errors set shared banner but never clear `detailPred` on engine switch race; percent formatting `(x*100).toFixed(1)` on undefined yields `NaN%` when `after_repair.fault_probability` missing (`:592`). |

### 6.6 Module E — Analytics & Audit (`AnalyticsAuditView.jsx`)

| ID | Sev | Finding |
|---|---|---|
| FE-1 | Med | No loading state and no stale guard (`:14-28`): when switching engine/scope the previous summary remains visible until the new one arrives, and an out-of-order response can win. `summary` of "fleet" scope also counts fixture engines (H-06). |
| FE-2 | Low | `downloadReportJson` (`:45-54`) revokes the object URL synchronously after `click()` (works in Chromium, flaky in some browsers); report strips `rul_capability` client-side only (backend still sends it). `fault_rate*100` assumes numeric. |
| FE-3 | Info | Positives: separated analytics counters (predictions vs diagnostics vs forecasts vs work-orders), honest RUL omission, JSON export of diagnostic report. |

### 6.7 Engine switching / input-mode switching / stale results — summary

| Behaviour | Result |
|---|---|
| Navigation | 5 sidebar tabs, `aria-current`, collapsible + mobile drawer: **OK** |
| Tab persistence | Preserved (all views stay mounted). Side effect: hidden-tab fetches (F-02), draft loss on reactivation (F-03). |
| Engine switching | Workbench clears results; others reload; **races** (F-01) |
| Input-mode switching | Workbench/Forecast reset results and errors; **JSON/preset state not reset** (FA-4); History/Twin/Ingest paths have **no mode concept** (FB-2, FC-1, FD-2) |
| Stale result handling | Mostly absent (F-01) |
| Form validation | Numeric/finite only; no physical range check; no ID pattern (F-07) |
| Loading/error/empty | Present in all views except Analytics loading (FE-1) |
| API integration | Endpoint names/fields match backend except the broken `/sensors/diagnose` physical path (C1) and missing `input_mode` on ingest (C4) |

---

## 7. Test-suite audit (static; execution blocked by sandbox, see header)

- 24 backend tests (`tests/*.py`) + 4 frontend (mocked) tests. Backend tests use per-test temp DB via `create_app(db_path=…)` (good) **but** import `backend.main` which instantiates the production-DB app at import (A-02).
- **Stale test:** `test_input_modes.py::test_physical_mode_sensor_diagnose_and_plausibility` (`:217-254`) asserts behaviour removed by the current implementation (`full_ml_prediction_ran is False`, only EGR converted, `abnormal_sensors` containing `EngRPM` for 12 000 RPM) and the route currently raises `NameError` (C1) → fails.
- `test_physical_mode_parity.py` is circular for calibration (C2) and checks `fault_probability` equality only for engineered inputs; does **not** test `save_to_history` parity (H-01), sequence-mode mismatch (C4), ingest modes (C4), verify-failure status (H-02), forecast verification units (C3), dedupe uniqueness/concurrency (H-05), status transitions (H-03), `DELETE` readings, CORS, size limits.
- No coverage tooling, no CI, no load/performance test, no migration test against an old-schema DB, no DB fixture isolation guard (`conftest.py` absent).
- Positive: frozen artifact SHA-256 test (verified matching today), scenario tests for MAF/MAP drift, honest-RUL test, sensor-level partial-diagnosis tests.

---

## 8. Prioritised remediation plan

**P0 (block release)**
1. Fix `/sensors/diagnose` physical branch (C1) + replace stale test. 
2. Resolve physical calibration truth (C2): real μ/σ with provenance, or audit-only mode; make UI/API/catalog consistent.
3. Add `input_mode` to ingest and a single mode resolver for `reading`/`sequence`/`diagnose` (C4); quarantine `sensor_readings.id=451`; guard z-mode inputs against obviously physical magnitudes.
4. Fix forecast verification units/ordering/filters; make verification non-GET (C3).
5. Add auth + CORS allow-list; protect `DELETE`/overwrite (H-04/S-01/S-02).

**P1**
6. Fix physical `/predict` context ordering & parity (H-01/H-08); one transaction per request (M-05).
7. Verification endpoint: constrain `status`, force non-Resolved on failure, idempotency, transaction (H-02); `CHECK` constraints + transitions (H-03).
8. Unique partial index for open work-orders + cleanup (H-05); purge/quarantine fixture engines, normalise engine IDs, enforce test-DB isolation and remove import-time DB creation (`create_app` factory + lazy app) (H-06/A-02).
9. Frontend: `AbortController` + request-id guards in every view, remove `eslint-disable` and fix deps; preserve drafts; send `input_mode` on all ingest paths; default verify status to non-terminal (F-01/F-03/FB-2/FC-1/FD-2).

**P2**
10. Input bounds (sequence length, aux telemetry size, timestamp normalisation to UTC `Z`), logging + request IDs, response models, indexes, schema migrations table, caching of metrics/presets/twin, DB backup job (`VACUUM INTO` / `.backup` + retention), model manifest verified at load, git + `.gitignore` + CI (pytest, vitest, ruff, `pip-audit`, `npm audit`), requirements split (runtime/dev/training), root cleanup.

---

## 9. Evidence artefacts
- `scratch/probe2.py` / `probe2_out.txt` — runtime reproductions (C1, C4, H-01, H-02, H-03, M-01, M-02, C3, S-05, CORS config).
- `scratch/dbaudit.py`, `scratch/db2.py` — DB copy analytics.
- All under `C:\Users\PALAK\.gemini\antigravity\brain\9e57acdd-11a6-48dd-962d-6ab6b9c20c60\scratch\` (project tree not modified except this report).
