"""FastAPI Application for AutoGuard AI Predictive Maintenance Backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import API_VERSION, APP_TITLE
from backend.database import DatabaseManager, utc_now_iso
from backend.schemas import (
    REQUIRED_SIGNALS,
    EngineCreateRequest,
    EngineDeleteRequest,
    EngineUpdateRequest,
    ForecastRequest,
    IngestRequest,
    MaintenanceUpdateRequest,
    MaintenanceVerifyRequest,
    PredictRequest,
    RULRequest,
    SensorDiagnoseRequest,
)
from backend.services.model_service import ModelService
from backend.services.physical_units import (
    build_physical_units_catalog,
    convert_and_audit_inputs,
    convert_standardized_forecast_to_physical,
)
from backend.services.sensor_diagnostics import build_sensor_capability_catalog


def create_app(
    db_path: Path | None = None,
    preload_models: bool = True,
    model_service: ModelService | None = None,
) -> FastAPI:
    db = DatabaseManager(db_path=db_path)
    ml = model_service or ModelService()
    if preload_models and not ml.loaded:
        ml.load()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        ml.ensure_loaded()
        yield
        db.close()

    app = FastAPI(
        title=APP_TITLE,
        version=API_VERSION,
        description=(
            "Supervised ML Predictive Maintenance Backend for Automotive Diesel Engines (V2). "
            "Supports 17-signal engine diagnostics, physics-informed residuals, multi-horizon sensor "
            "forecasting (+1/+3/+5/+10 steps), Digital Twin subsystem monitoring, SQLite persistence, "
            "and honest RUL capability reporting."
        ),
        lifespan=lifespan,
    )
    app.state.db = db
    app.state.ml = ml

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "https://autoguard-ai-frontend-h74t.onrender.com",
            "http://localhost:5173",
            "http://localhost:3000",
            "http://localhost:8000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8000",
        ],
        allow_origin_regex=r"^https?://.*\.onrender\.com$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )

    @app.exception_handler(ValueError)
    async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        origin = request.headers.get("origin")
        headers = {}
        if origin:
            headers["Access-Control-Allow-Origin"] = origin
            headers["Access-Control-Allow-Credentials"] = "true"
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal Server Error: {str(exc)}"},
            headers=headers,
        )

    # ------------------------------------------------------------------
    # Health, Schema, Metrics & Presets
    # ------------------------------------------------------------------
    @app.get("/", tags=["System"], include_in_schema=False)
    @app.get("/health", tags=["System"], include_in_schema=False)
    @app.get("/api/v1/health", tags=["System"])
    def health_check() -> dict[str, Any]:
        ml.ensure_loaded()
        summary = db.get_analytics_summary()
        return {
            "status": "ok",
            "api_version": API_VERSION,
            "models_loaded": {
                "binary_classifier_v2": ml.binary_pipeline is not None,
                "multiclass_classifier_v2": ml.multiclass_pipeline is not None,
                "sensor_forecaster_v2": ml.forecaster is not None,
            },
            "database_path": str(db.db_path),
            "counts": {
                "engines": summary["total_engines"],
                "sensor_readings": summary["total_sensor_readings"],
                "predictions": summary["total_predictions"],
            },
        }

    @app.get("/api/v1/models/metrics", tags=["System"])
    def get_model_metrics() -> dict[str, Any]:
        ml.ensure_loaded()
        return ml.get_model_metrics_payload()

    @app.get("/api/v1/sensors/schema", tags=["Sensors"])
    def get_sensor_schema() -> dict[str, Any]:
        return ml.get_sensor_schema()

    @app.get("/api/v1/sensors/units", tags=["Sensors"])
    def get_physical_sensor_units() -> dict[str, Any]:
        """Returns the physical units catalog, typical ranges, and calibration status for all signals."""
        return build_physical_units_catalog()

    @app.get("/api/v1/sensors/capabilities", tags=["Sensors"])
    def get_sensor_capabilities() -> dict[str, Any]:
        return build_sensor_capability_catalog()

    @app.post("/api/v1/sensors/diagnose", tags=["Sensors"])
    def diagnose_individual_sensors(req: SensorDiagnoseRequest) -> dict[str, Any]:
        db.ensure_engine(req.engine_id)
        engine_info = db.get_engine(req.engine_id)
        current_tests = int(engine_info.get("reading_count", 0)) if engine_info else 0
        if current_tests >= 20:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Engine '{req.engine_id}' has reached the maximum allowance of 20 test runs ({current_tests}/20). "
                    "Testing is completed for this engine. Additional test submissions are disabled. "
                    "Please select another registered engine or register a new test engine."
                ),
            )

        input_mode = req.input_mode or req.reading.input_mode or "standardized_zscore"

        if input_mode == "physical_measurement":
            audit = convert_and_audit_inputs(
                raw_inputs=req.reading.to_optional_dict(),
                input_mode="physical_measurement",
                exprs_value=req.reading.ExPrs,
                auxiliary_telemetry=req.reading.collect_unsupported_inputs(),
            )
            context_rows_diag: list[dict[str, float]] = []
            if req.use_history_context:
                recent = db.get_recent_readings(req.engine_id, limit=9, input_mode="physical_measurement")
                context_rows_diag = [r["signals"] for r in recent if all(s in r["signals"] for s in REQUIRED_SIGNALS)]
            diag = ml.diagnose_sensors_flexible(
                provided_signals=audit["converted_signals"],
                context_rows=context_rows_diag,
                exprs_value=req.reading.ExPrs,
                unsupported_inputs=req.reading.collect_unsupported_inputs(),
            )

            # Enrich sensor statuses with physical measurement metadata
            eval_map = {e["sensor_name"]: e for e in audit.get("physical_evaluations", [])}
            enriched_statuses = []
            abnormal_sensors = list(diag.get("abnormal_sensors", []))
            for s_item in diag.get("sensor_statuses", []):
                s_name = s_item.get("sensor_name")
                ev = eval_map.get(s_name)
                item_copy = dict(s_item)
                if ev:
                    item_copy["physical_reading"] = ev.get("entered_value")
                    item_copy["engineering_unit"] = ev.get("engineering_unit")
                    item_copy["converted_zscore"] = ev.get("converted_model_value")
                    item_copy["physical_plausibility"] = ev.get("status")
                    item_copy["calibration_status"] = ev.get("calibration_status")
                    if ev.get("status") == "Physical Out Of Range":
                        item_copy["status"] = "Abnormal"
                        item_copy["role_in_diagnosis"] = "physical_out_of_range"
                        item_copy["explanation"] = ev.get("note", f"{s_name} reading exceeds typical diesel physical limits.")
                enriched_statuses.append(item_copy)
                if item_copy.get("status") == "Abnormal" and not any(a.get("sensor_name") == s_name for a in abnormal_sensors):
                    abnormal_sensors.append(item_copy)

            full_ml_ran = bool(diag.get("full_ml_prediction_ran", False))
            provided_count = len([k for k, v in audit["converted_signals"].items() if v is not None])
            abnormal_count = len(abnormal_sensors)
            watch_count = len([s for s in enriched_statuses if s.get("status") == "Watch"])
            normal_count = len([s for s in enriched_statuses if s.get("status") == "Normal"])
            not_provided_count = len([e for e in audit["physical_evaluations"] if e.get("status") == "Not Provided"])

            diag_out = {
                "mode": "physical_measurement_calibrated" if full_ml_ran else "partial_physical_check",
                "input_mode": "physical_measurement",
                "full_ml_prediction_ran": full_ml_ran,
                "conversion_status": "calibrated" if full_ml_ran else "partial_calibrated",
                "conversion_summary": f"{provided_count}/17 signals converted via automotive diesel baseline parameters.",
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": audit.get("unconverted_signals", []),
                "physical_evaluations": audit["physical_evaluations"],
                "sensor_statuses": enriched_statuses,
                "abnormal_sensors": abnormal_sensors,
                "abnormal_sensor_count": abnormal_count,
                "watch_sensor_count": watch_count,
                "normal_sensor_count": normal_count,
                "not_provided_count": not_provided_count,
                "missing_required_signals": diag.get(
                    "missing_required_signals",
                    [e["sensor_name"] for e in audit.get("physical_evaluations", []) if e.get("status") == "Not Provided"],
                ),
                "range_warnings": audit.get("warnings", []) + diag.get("range_warnings", []),
                "top_cross_sensor_residuals": diag.get("top_cross_sensor_residuals", []),
                "component_health": diag.get("component_health", []),
            }
            if full_ml_ran:
                diag_out["condition"] = diag.get("condition")
                diag_out["fault_probability"] = diag.get("fault_probability")
                diag_out["predicted_fault_category"] = diag.get("predicted_fault_category")
                diag_out["multiclass_confidence"] = diag.get("multiclass_confidence")
                diag_out["engine_priority"] = diag.get("engine_priority")
                diag_out["maintenance"] = diag.get("maintenance")
            run_id = db.insert_sensor_diagnostic_run(req.engine_id, diag_out)
            return {
                "engine_id": req.engine_id,
                "diagnostic_run_id": run_id,
                "diagnosed_at": utc_now_iso(),
                "data_source": "manual_physical_check",
                **diag_out,
            }

        context_rows: list[dict[str, float]] = []
        if req.use_history_context and db.get_engine(req.engine_id):
            recent = db.get_recent_readings(req.engine_id, limit=9, input_mode="standardized_zscore")
            context_rows = [r["signals"] for r in recent if all(s in r["signals"] for s in REQUIRED_SIGNALS)]
        diag_out = ml.diagnose_sensors_flexible(
            provided_signals=req.reading.to_optional_dict(),
            context_rows=context_rows,
            exprs_value=req.reading.ExPrs,
            unsupported_inputs=req.reading.collect_unsupported_inputs(),
        )
        diag_out["input_mode"] = "standardized_zscore"
        run_id = db.insert_sensor_diagnostic_run(req.engine_id, diag_out)
        return {
            "engine_id": req.engine_id,
            "diagnostic_run_id": run_id,
            "diagnosed_at": utc_now_iso(),
            "data_source": "manual_partial_check",
            **diag_out,
        }

    @app.get("/api/v1/sensors/diagnostics/history", tags=["Sensors"])
    def list_sensor_diagnostics_history(
        engine_id: str | None = None,
        limit: int = Query(default=30, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        total, items = db.list_sensor_diagnostic_runs(engine_id=engine_id, limit=limit, offset=offset)
        return {"total": total, "limit": limit, "offset": offset, "items": items}

    @app.get("/api/v1/sensors/presets", tags=["Sensors"])
    def get_sensor_presets() -> dict[str, Any]:
        ml.ensure_loaded()
        return {
            "source_split": "untouched chronological test set",
            "classes_available": sorted(ml.sample_sequences.keys()),
            "presets": ml.sample_sequences,
        }

    # ------------------------------------------------------------------
    # Engines Registry
    # ------------------------------------------------------------------
    @app.post("/api/v1/engines", tags=["Engines"], status_code=201)
    def create_or_update_engine(req: EngineCreateRequest) -> dict[str, Any]:
        try:
            engine = db.register_engine(
                engine_id=req.engine_id,
                name=req.name,
                engine_model=req.engine_model,
                location=req.location,
                notes=req.notes,
                manufacturer=req.manufacturer,
                classification=req.classification,
            )
            return {"engine": engine}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))

    @app.patch("/api/v1/engines/{engine_id}", tags=["Engines"])
    def update_engine(engine_id: str, req: EngineUpdateRequest) -> dict[str, Any]:
        existing = db.get_engine(engine_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        try:
            updated = db.update_engine(engine_id=engine_id, updates=req.model_dump(exclude_unset=True))
            return {"engine": updated}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))

    @app.get("/api/v1/engines", tags=["Engines"])
    def list_engines(include_archived: bool = True) -> dict[str, Any]:
        all_engines = db.list_engines()
        operational_count = sum(1 for e in all_engines if e.get("classification") == "Operational")
        test_count = sum(1 for e in all_engines if e.get("classification") == "Test")
        archived_count = sum(1 for e in all_engines if e.get("classification") == "Archived")
        engines_out = all_engines if include_archived else [e for e in all_engines if e.get("classification") != "Archived"]
        return {
            "engines": engines_out,
            "active_count": operational_count + test_count,
            "operational_count": operational_count,
            "test_count": test_count,
            "archived_count": archived_count,
            "max_registered_limit": 15,
            "max_tests_limit": 20,
            "limit_reached": operational_count >= 15,
        }

    @app.get("/api/v1/engines/{engine_id}", tags=["Engines"])
    def get_engine(engine_id: str) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        return {"engine": engine}

    @app.get("/api/v1/engines/{engine_id}/deletion-summary", tags=["Engines"])
    def get_engine_deletion_summary(engine_id: str) -> dict[str, Any]:
        existing = db.get_engine(engine_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        return db.get_engine_deletion_summary(engine_id)

    @app.post("/api/v1/engines/{engine_id}/archive", tags=["Engines"])
    def archive_engine(engine_id: str) -> dict[str, Any]:
        existing = db.get_engine(engine_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        engine = db.archive_engine(engine_id)
        return {"engine": engine, "message": f"Engine '{engine_id}' has been archived. All records preserved."}

    @app.post("/api/v1/engines/{engine_id}/reactivate", tags=["Engines"])
    def reactivate_engine(engine_id: str) -> dict[str, Any]:
        existing = db.get_engine(engine_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        try:
            engine = db.reactivate_engine(engine_id)
            return {"engine": engine, "message": f"Engine '{engine_id}' has been restored to Operational status."}
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))

    @app.delete("/api/v1/engines/{engine_id}", tags=["Engines"])
    def delete_engine(engine_id: str, req: EngineDeleteRequest) -> dict[str, Any]:
        existing = db.get_engine(engine_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        if req.confirm_engine_id.strip() != engine_id.strip():
            raise HTTPException(
                status_code=400,
                detail=f"Confirmation mismatch: You must type the exact engine ID '{engine_id}' to permanently delete it (received '{req.confirm_engine_id}').",
            )
        try:
            res = db.delete_engine_permanently(
                engine_id=engine_id,
                confirm_engine_id=req.confirm_engine_id,
                reason=req.reason,
            )
            return res
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    # ------------------------------------------------------------------
    # Prediction & Predictive Maintenance Workflow
    # ------------------------------------------------------------------
    @app.post("/api/v1/predict", tags=["Prediction"])
    def predict(req: PredictRequest) -> dict[str, Any]:
        db.ensure_engine(req.engine_id)

        # Enforce Limit 2: Testing Per Engine (Maximum 20 test runs per registered engine)
        engine_info = db.get_engine(req.engine_id)
        current_tests = int(engine_info.get("reading_count", 0)) if engine_info else 0
        new_tests = len(req.sequence) if req.sequence else 1
        if current_tests >= 20:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Engine '{req.engine_id}' has reached the maximum allowance of 20 test runs ({current_tests}/20). "
                    "Testing is completed for this engine. Additional test submissions are disabled. "
                    "Please select another registered engine or register a new test engine."
                ),
            )

        effective_mode = req.input_mode
        if req.reading and getattr(req.reading, "input_mode", None) == "physical_measurement":
            effective_mode = "physical_measurement"

        if effective_mode == "physical_measurement":
            latest_item = req.sequence[-1] if req.sequence else req.reading
            assert latest_item is not None
            raw_sigs = latest_item.to_signal_dict()
            unsupported_dict = latest_item.collect_unsupported_inputs()
            audit = convert_and_audit_inputs(
                raw_inputs=raw_sigs,
                input_mode="physical_measurement",
                exprs_value=latest_item.ExPrs,
                auxiliary_telemetry=unsupported_dict,
            )
            context_rows_phys = []
            if req.use_history_context:
                recent_phys = db.get_recent_readings(req.engine_id, limit=9, input_mode="physical_measurement")
                context_rows_phys = [r["signals"] for r in recent_phys if all(s in r["signals"] for s in REQUIRED_SIGNALS)]

            latest_reading_id = None
            if req.save_to_history:
                latest_reading_id = db.insert_sensor_reading(
                    engine_id=req.engine_id,
                    signals=audit["converted_signals"],
                    source=req.source,
                    recorded_at=latest_item.recorded_at,
                    exprs_value=latest_item.ExPrs,
                    auxiliary_telemetry=unsupported_dict,
                    range_warnings=audit["warnings"],
                    input_mode="physical_measurement",
                    raw_inputs=audit["raw_inputs"],
                    converted_signals=audit["converted_signals"],
                )

            result = ml.predict_with_context(
                context_rows=context_rows_phys,
                latest_signals=audit["converted_signals"],
                exprs_value=None,
                unsupported_inputs=unsupported_dict,
            )

            # Enrich sensor diagnostics with physical measurement metadata
            eval_map = {e["sensor_name"]: e for e in audit.get("physical_evaluations", [])}
            if "sensor_diagnostics" in result and "sensor_statuses" in result["sensor_diagnostics"]:
                for s_item in result["sensor_diagnostics"]["sensor_statuses"]:
                    s_name = s_item.get("sensor_name")
                    ev = eval_map.get(s_name)
                    if ev:
                        s_item["physical_reading"] = ev.get("entered_value")
                        s_item["engineering_unit"] = ev.get("engineering_unit")
                        s_item["converted_zscore"] = ev.get("converted_model_value")
                        s_item["physical_plausibility"] = ev.get("status")
                        s_item["calibration_status"] = ev.get("calibration_status")

            if "maintenance" in result and "relevant_sensors" in result["maintenance"]:
                for rs in result["maintenance"]["relevant_sensors"]:
                    s_name = rs.get("sensor")
                    ev = eval_map.get(s_name)
                    if ev:
                        rs["physical_reading"] = ev.get("entered_value")
                        rs["engineering_unit"] = ev.get("engineering_unit")
                        rs["converted_zscore"] = ev.get("converted_model_value")

            prediction_id: int | None = None
            maintenance_ticket_id: int | None = None
            if req.save_to_history:
                create_ticket = result["condition"] == "Faulty" or result["priority"] != "Low"
                result["input_mode"] = "physical_measurement"
                prediction_id, maintenance_ticket_id = db.insert_prediction_and_maintenance(
                    engine_id=req.engine_id,
                    reading_id=latest_reading_id,
                    pred_payload=result,
                    maint_payload=result["maintenance"] if create_ticket else None,
                )

            return {
                "engine_id": req.engine_id,
                "prediction_id": prediction_id,
                "reading_id": latest_reading_id,
                "maintenance_ticket_id": maintenance_ticket_id,
                "input_mode": "physical_measurement",
                "physical_prediction_supported": True,
                "diagnostic_timestamp": utc_now_iso(),
                "data_source": req.source,
                "condition": result["condition"],
                "overall_condition": result.get("overall_condition", result["condition"]),
                "is_conflicting_evidence": result.get("is_conflicting_evidence", False),
                "fault_probability": result["fault_probability"],
                "binary_threshold": result["binary_threshold"],
                "binary_confidence": result["binary_confidence"],
                "predicted_fault_category": result["predicted_fault_category"],
                "multiclass_confidence": result["multiclass_confidence"],
                "class_probabilities": result["class_probabilities"],
                "top_sensor_residuals_z": result["top_sensor_residuals_z"],
                "health_residual_norm": result["health_residual_norm"],
                "priority": result["priority"],
                "maintenance": result["maintenance"],
                "sensor_diagnostics": result["sensor_diagnostics"],
                "component_health": result["component_health"],
                "fault_evidence_consistency": result["fault_evidence_consistency"],
                "model_disagreement": result["model_disagreement"],
                "uncertainty_warnings": result["uncertainty_warnings"],
                "range_warnings": [*audit["warnings"], *result["range_warnings"]],
                "ignored_unsupported_fields": [str(k) for k in unsupported_dict.keys()],
                "temporal_context_rows": len(context_rows_phys) + 1,
                "latency_ms": result["latency_ms"],
                "forecast": None,
                "rul": ml.get_rul_capability_payload(health_residual_norm=result["health_residual_norm"]),
                "engine_test_count": current_tests + (1 if req.save_to_history else 0),
                "max_tests_per_engine": 20,
                "test_limit_reached": (current_tests + (1 if req.save_to_history else 0)) >= 20,
                "tests_remaining": max(0, 20 - (current_tests + (1 if req.save_to_history else 0))),
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": [],
                "physical_evaluations": audit["physical_evaluations"],
                "verified_count": audit["verified_count"],
                "uncalibrated_count": 0,
            }

        if req.sequence is not None:
            seq_list = req.sequence
            reading_ids: list[int] = []
            if req.save_to_history:
                for item in seq_list:
                    rid = db.insert_sensor_reading(
                        engine_id=req.engine_id,
                        signals=item.to_signal_dict(),
                        source=req.source,
                        recorded_at=item.recorded_at,
                        exprs_value=item.ExPrs,
                        auxiliary_telemetry=item.collect_unsupported_inputs(),
                        input_mode="standardized_zscore",
                        raw_inputs=item.to_signal_dict(),
                        converted_signals=item.to_signal_dict(),
                    )
                    reading_ids.append(rid)
            latest_item = seq_list[-1]
            latest_reading_id = reading_ids[-1] if reading_ids else None
            context_rows = [item.to_signal_dict() for item in seq_list[:-1]]
            full_seq_dicts = [item.to_signal_dict() for item in seq_list]
        else:
            assert req.reading is not None
            latest_item = req.reading
            context_rows = []
            if req.use_history_context:
                recent = db.get_recent_readings(req.engine_id, limit=9, input_mode="standardized_zscore")
                context_rows = [r["signals"] for r in recent if all(s in r["signals"] for s in REQUIRED_SIGNALS)]
            latest_reading_id = None
            if req.save_to_history:
                latest_reading_id = db.insert_sensor_reading(
                    engine_id=req.engine_id,
                    signals=latest_item.to_signal_dict(),
                    source=req.source,
                    recorded_at=latest_item.recorded_at,
                    exprs_value=latest_item.ExPrs,
                    auxiliary_telemetry=latest_item.collect_unsupported_inputs(),
                    input_mode="standardized_zscore",
                    raw_inputs=latest_item.to_signal_dict(),
                    converted_signals=latest_item.to_signal_dict(),
                )
            full_seq_dicts = [*context_rows, latest_item.to_signal_dict()]

        result = ml.predict_with_context(
            context_rows=context_rows,
            latest_signals=latest_item.to_signal_dict(),
            exprs_value=latest_item.ExPrs,
            unsupported_inputs=latest_item.collect_unsupported_inputs(),
        )

        # Persist prediction + actionable maintenance alert if fault or non-Low priority
        prediction_id: int | None = None
        maintenance_ticket_id: int | None = None
        if req.save_to_history:
            create_ticket = result["condition"] == "Faulty" or result["priority"] != "Low"
            result["input_mode"] = "standardized_zscore"
            prediction_id, maintenance_ticket_id = db.insert_prediction_and_maintenance(
                engine_id=req.engine_id,
                reading_id=latest_reading_id,
                pred_payload=result,
                maint_payload=result["maintenance"] if create_ticket else None,
            )

        forecast_payload: dict[str, Any] | None = None
        if req.include_forecast:
            if len(full_seq_dicts) >= 5:
                seq_5 = full_seq_dicts[-5:]
                forecast_payload = ml.forecast_with_projected_risk(seq_5)
                forecast_payload["supported"] = True
            else:
                forecast_payload = {
                    "supported": False,
                    "reason": (
                        f"Insufficient history for forecasting ({len(full_seq_dicts)} step(s) available; "
                        f"minimum 5 consecutive steps required)."
                    ),
                }

        return {
            "engine_id": req.engine_id,
            "prediction_id": prediction_id,
            "reading_id": latest_reading_id,
            "maintenance_ticket_id": maintenance_ticket_id,
            "input_mode": "standardized_zscore",
            "physical_prediction_supported": True,
            "diagnostic_timestamp": utc_now_iso(),
            "data_source": req.source,
            "condition": result["condition"],
            "overall_condition": result.get("overall_condition", result["condition"]),
            "is_conflicting_evidence": result.get("is_conflicting_evidence", False),
            "fault_probability": result["fault_probability"],
            "binary_threshold": result["binary_threshold"],
            "binary_confidence": result["binary_confidence"],
            "predicted_fault_category": result["predicted_fault_category"],
            "multiclass_confidence": result["multiclass_confidence"],
            "class_probabilities": result["class_probabilities"],
            "top_sensor_residuals_z": result["top_sensor_residuals_z"],
            "health_residual_norm": result["health_residual_norm"],
            "priority": result["priority"],
            "maintenance": result["maintenance"],
            "sensor_diagnostics": result["sensor_diagnostics"],
            "component_health": result["component_health"],
            "fault_evidence_consistency": result["fault_evidence_consistency"],
            "model_disagreement": result["model_disagreement"],
            "uncertainty_warnings": result["uncertainty_warnings"],
            "range_warnings": result["range_warnings"],
            "ignored_unsupported_fields": result["ignored_unsupported_fields"],
            "temporal_context_rows": result["temporal_context_rows"],
            "latency_ms": result["latency_ms"],
            "forecast": forecast_payload,
            "rul": ml.get_rul_capability_payload(health_residual_norm=result["health_residual_norm"]),
            "engine_test_count": current_tests + (new_tests if req.save_to_history else 0),
            "max_tests_per_engine": 20,
            "test_limit_reached": (current_tests + (new_tests if req.save_to_history else 0)) >= 20,
            "tests_remaining": max(0, 20 - (current_tests + (new_tests if req.save_to_history else 0))),
        }

    @app.get("/api/v1/predictions/history", tags=["Prediction"])
    def list_prediction_history(
        engine_id: str | None = None,
        condition: str | None = None,
        fault_category: str | None = None,
        limit: int = Query(default=50, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        total, items = db.list_predictions(
            engine_id=engine_id,
            condition=condition,
            fault_category=fault_category,
            limit=limit,
            offset=offset,
        )
        return {"total": total, "limit": limit, "offset": offset, "items": items}

    @app.get("/api/v1/predictions/{prediction_id}", tags=["Prediction"])
    def get_prediction_detail(prediction_id: int) -> dict[str, Any]:
        item = db.get_prediction(prediction_id)
        if not item:
            raise HTTPException(status_code=404, detail=f"Prediction '{prediction_id}' not found.")
        return item

    # ------------------------------------------------------------------
    # Sensor Monitoring & Digital Twin
    # ------------------------------------------------------------------
    @app.post("/api/v1/monitoring/ingest", tags=["Monitoring"])
    def ingest_sensor_stream(req: IngestRequest) -> dict[str, Any]:
        db.ensure_engine(req.engine_id)
        effective_mode = getattr(req, "input_mode", None) or "standardized_zscore"
        if effective_mode not in ("standardized_zscore", "physical_measurement"):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid input_mode '{effective_mode}'. Must be 'standardized_zscore' or 'physical_measurement'.",
            )

        # Enforce strict prohibition on mixed input modes within the batch
        for idx, item in enumerate(req.readings):
            item_mode = getattr(item, "input_mode", None)
            if item_mode and item_mode != effective_mode:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Mixed input modes are strictly prohibited within a single ingest batch: "
                        f"batch specifies '{effective_mode}', but reading at index {idx} specifies '{item_mode}'."
                    ),
                )

        inserted_ids: list[int] = []
        for item in req.readings:
            raw_dict = item.to_signal_dict()
            if effective_mode == "physical_measurement":
                audit = convert_and_audit_inputs(
                    raw_inputs=raw_dict,
                    input_mode="physical_measurement",
                    exprs_value=item.ExPrs,
                    auxiliary_telemetry=item.collect_unsupported_inputs(),
                )
                rid = db.insert_sensor_reading(
                    engine_id=req.engine_id,
                    signals=audit["converted_signals"],
                    source=req.source,
                    recorded_at=item.recorded_at,
                    exprs_value=item.ExPrs,
                    auxiliary_telemetry=item.collect_unsupported_inputs(),
                    range_warnings=audit.get("warnings"),
                    input_mode="physical_measurement",
                    raw_inputs=raw_dict,
                    converted_signals=audit["converted_signals"],
                )
            else:
                # In standardized z-score mode, guard against obvious physical magnitudes (>100)
                if raw_dict.get("EngRPM", 0) > 100 or raw_dict.get("TempEGR", 0) > 100:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            f"Reading signals (EngRPM={raw_dict.get('EngRPM')}, TempEGR={raw_dict.get('TempEGR')}) "
                            f"exceed standardized z-score bounds (|z| <= 100). "
                            "Submit with input_mode='physical_measurement' if sending engineering units."
                        ),
                    )
                rid = db.insert_sensor_reading(
                    engine_id=req.engine_id,
                    signals=raw_dict,
                    source=req.source,
                    recorded_at=item.recorded_at,
                    exprs_value=item.ExPrs,
                    auxiliary_telemetry=item.collect_unsupported_inputs(),
                    range_warnings=None,
                    input_mode="standardized_zscore",
                    raw_inputs=raw_dict,
                    converted_signals=raw_dict,
                )
            inserted_ids.append(rid)

        latest_prediction = None
        if req.run_prediction_on_latest and inserted_ids:
            recent = db.get_recent_readings(req.engine_id, limit=10, input_mode=effective_mode)
            seq_sigs = [r["signals"] for r in recent if all(s in r["signals"] for s in REQUIRED_SIGNALS)]
            if seq_sigs:
                pred = ml.predict_with_context(
                    context_rows=seq_sigs[:-1],
                    latest_signals=seq_sigs[-1],
                    exprs_value=recent[-1].get("exprs_value"),
                    unsupported_inputs=recent[-1].get("auxiliary_telemetry"),
                )
                create_ticket = pred["condition"] == "Faulty" or pred["priority"] != "Low"
                pid, mid = db.insert_prediction_and_maintenance(
                    engine_id=req.engine_id,
                    reading_id=inserted_ids[-1],
                    pred_payload=pred,
                    maint_payload=pred["maintenance"] if create_ticket else None,
                )
                latest_prediction = {"prediction_id": pid, "maintenance_ticket_id": mid, **pred}

        return {
            "engine_id": req.engine_id,
            "input_mode": effective_mode,
            "ingested_count": len(inserted_ids),
            "latest_reading_id": inserted_ids[-1],
            "latest_prediction": latest_prediction,
        }

    @app.get("/api/v1/monitoring/{engine_id}/stream", tags=["Monitoring"])
    def get_monitoring_stream(
        engine_id: str,
        limit: int = Query(default=50, ge=1, le=500),
        input_mode: str | None = Query(default=None),
    ) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        readings = db.get_recent_readings(engine_id, limit=limit, input_mode=input_mode)
        total_stored = db.count_sensor_readings(engine_id, input_mode=input_mode)
        return {
            "engine_id": engine_id,
            "count": len(readings),
            "total_stored": total_stored,
            "input_mode": input_mode,
            "stream_audit": db.audit_sensor_stream(readings),
            "readings": readings,
        }

    @app.delete("/api/v1/monitoring/{engine_id}/readings", tags=["Monitoring"])
    def clear_engine_history(engine_id: str) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        cleared = db.clear_engine_history(engine_id)
        return {
            "engine_id": engine_id,
            "cleared_readings_count": cleared,
            "message": f"Successfully cleared {cleared} stored telemetry reading(s) for {engine_id}.",
        }

    @app.get("/api/v1/digital-twin/{engine_id}", tags=["Digital Twin"])
    def get_digital_twin(engine_id: str) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        recent = db.get_recent_readings(engine_id, limit=10)
        _, preds = db.list_predictions(engine_id=engine_id, limit=1, offset=0)
        latest_pred = preds[0] if preds else None
        twin = ml.build_digital_twin_state(engine, recent, latest_pred)
        twin["stream_audit"] = db.audit_sensor_stream(recent)
        twin["total_stored_readings"] = db.count_sensor_readings(engine_id)
        return twin

    # ------------------------------------------------------------------
    # Maintenance History & Status Workflow
    # ------------------------------------------------------------------
    @app.get("/api/v1/maintenance", tags=["Maintenance"])
    def list_maintenance_records(
        engine_id: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        limit: int = Query(default=50, ge=1, le=500),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        total, items = db.list_maintenance(
            engine_id=engine_id, status=status, priority=priority, limit=limit, offset=offset
        )
        return {"total": total, "limit": limit, "offset": offset, "items": items}

    @app.patch("/api/v1/maintenance/{record_id}", tags=["Maintenance"])
    def update_maintenance_record(record_id: int, req: MaintenanceUpdateRequest) -> dict[str, Any]:
        existing = db.get_maintenance_record(record_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Maintenance record '{record_id}' not found.")
        try:
            updated = db.update_maintenance(
                record_id=record_id, status=req.status, technician_notes=req.technician_notes
            )
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))
        return {"record": updated}

    @app.post("/api/v1/maintenance/{record_id}/verify", tags=["Maintenance"])
    def verify_maintenance_record(record_id: int, req: MaintenanceVerifyRequest) -> dict[str, Any]:
        existing = db.get_maintenance_record(record_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Maintenance record '{record_id}' not found.")

        engine_id = existing["engine_id"]
        db.ensure_engine(engine_id)

        input_mode = req.input_mode or getattr(req.reading, "input_mode", None) or "standardized_zscore"
        reading_item = req.reading

        if input_mode == "physical_measurement":
            raw_sigs = reading_item.to_signal_dict()
            unsupported_dict = reading_item.collect_unsupported_inputs()
            audit = convert_and_audit_inputs(
                raw_inputs=raw_sigs,
                input_mode="physical_measurement",
                exprs_value=reading_item.ExPrs,
                auxiliary_telemetry=unsupported_dict,
            )
            recent_phys = db.get_recent_readings(engine_id, limit=9, input_mode="physical_measurement")
            context_rows = [r["signals"] for r in recent_phys if all(s in r["signals"] for s in REQUIRED_SIGNALS)]

            new_reading_id = db.insert_sensor_reading(
                engine_id=engine_id,
                signals=audit["converted_signals"],
                source="post_maintenance_verification",
                recorded_at=reading_item.recorded_at,
                exprs_value=reading_item.ExPrs,
                auxiliary_telemetry=unsupported_dict,
                range_warnings=audit.get("warnings", []),
                input_mode="physical_measurement",
                raw_inputs=audit["raw_inputs"],
                converted_signals=audit["converted_signals"],
            )

            new_result = ml.predict_with_context(
                context_rows=context_rows,
                latest_signals=audit["converted_signals"],
                exprs_value=None,
                unsupported_inputs=unsupported_dict,
            )
        else:
            recent = db.get_recent_readings(engine_id, limit=9, input_mode="standardized_zscore")
            context_rows = [r["signals"] for r in recent if all(s in r["signals"] for s in REQUIRED_SIGNALS)]

            new_reading_id = db.insert_sensor_reading(
                engine_id=engine_id,
                signals=reading_item.to_signal_dict(),
                source="post_maintenance_verification",
                recorded_at=reading_item.recorded_at,
                exprs_value=reading_item.ExPrs,
                auxiliary_telemetry=reading_item.collect_unsupported_inputs(),
                input_mode="standardized_zscore",
                raw_inputs=reading_item.to_signal_dict(),
                converted_signals=reading_item.to_signal_dict(),
            )

            new_result = ml.predict_with_context(
                context_rows=context_rows,
                latest_signals=reading_item.to_signal_dict(),
                exprs_value=reading_item.ExPrs,
                unsupported_inputs=reading_item.collect_unsupported_inputs(),
            )

        new_pred_id, _ = db.insert_prediction_and_maintenance(
            engine_id=engine_id,
            reading_id=new_reading_id,
            pred_payload=new_result,
            maint_payload=None,
        )

        old_pred = db.get_prediction(existing["prediction_id"]) if existing.get("prediction_id") else None

        new_condition = new_result["condition"]
        new_res_norm = new_result["health_residual_norm"]
        new_abn_count = len(new_result.get("sensor_diagnostics", {}).get("abnormal_sensors", []))

        if new_condition == "Healthy" and new_abn_count == 0 and new_res_norm < 2.78:
            verdict = "Verified Restored"
            target_status = "Resolved" if req.status in (None, "Resolved") else req.status
            verdict_explanation = (
                f"Post-maintenance sensor verification confirmed engine health restoration. "
                f"Binary fault probability dropped to {new_result['fault_probability']:.1%}, "
                f"and physics residual norm normalized to {new_res_norm:.2f} (zero abnormal sensors)."
            )
        elif new_condition == "Healthy":
            verdict = "Partially Restored (Watch Level)"
            # Inconclusive / Watch Level: Cannot mark Resolved; remains under observation
            target_status = "In Progress"
            verdict_explanation = (
                f"Binary classification returned Healthy ({new_result['fault_probability']:.1%}), "
                f"but residual norm ({new_res_norm:.2f}) or watch sensors remain slightly elevated. "
                f"Ticket status kept as 'In Progress' for continued observation (resolution withheld)."
            )
        else:
            verdict = "Verification Failed - Residual Anomaly Still Present"
            # Failed verification: Cannot mark Resolved; ticket remains active
            target_status = "In Progress" if existing.get("status") == "In Progress" else "Open"
            verdict_explanation = (
                f"Engine remains Faulty ({new_result['fault_probability']:.1%} fault prob, "
                f"predicted {new_result['predicted_fault_category']}, {new_abn_count} abnormal sensor(s)). "
                f"Physical repair did not clear the anomaly; ticket status kept active (cannot be marked 'Resolved')."
            )

        comparison = {
            "record_id": record_id,
            "engine_id": engine_id,
            "verification_verdict": verdict,
            "verdict_explanation": verdict_explanation,
            "verified_at": utc_now_iso(),
            "technician_repair_notes": req.technician_repair_notes,
            "before_repair": {
                "prediction_id": old_pred["id"] if old_pred else None,
                "condition": old_pred["condition"] if old_pred else "Unknown",
                "fault_category": old_pred["predicted_fault_category"] if old_pred else existing["fault_category"],
                "fault_probability": old_pred["fault_probability"] if old_pred else None,
                "health_residual_norm": old_pred["health_residual_norm"] if old_pred else None,
                "priority": existing["priority"],
                "created_at": existing["created_at"],
            },
            "after_repair": {
                "prediction_id": new_pred_id,
                "condition": new_condition,
                "fault_category": new_result["predicted_fault_category"],
                "fault_probability": new_result["fault_probability"],
                "health_residual_norm": new_res_norm,
                "priority": new_result["priority"],
                "abnormal_sensor_count": new_abn_count,
            },
            "residual_norm_delta": round((old_pred["health_residual_norm"] - new_res_norm), 4)
            if old_pred and old_pred.get("health_residual_norm") is not None
            else None,
        }

        updated_record = db.record_maintenance_verification(
            record_id=record_id,
            verification_reading_id=new_reading_id,
            verification_prediction_id=new_pred_id,
            verification_status=verdict,
            verification_comparison=comparison,
            technician_notes=req.technician_repair_notes,
            status=target_status,
        )

        return {
            "record": updated_record,
            "comparison": comparison,
            "new_prediction": new_result,
        }

    # ------------------------------------------------------------------
    # Supervised Multi-Horizon Sensor Forecasting & Honest RUL Endpoint
    # ------------------------------------------------------------------
    @app.get("/api/v1/forecast/requirements", tags=["Forecasting"])
    def get_forecast_requirements() -> dict[str, Any]:
        ml.ensure_loaded()
        assert ml.forecaster is not None
        return {
            "supported": True,
            "model": "Multi-Horizon Ridge Forecaster V2",
            "min_history_steps": 5,
            "max_history_steps": 5,
            "strict_history_steps": 5,
            "recommended_history_steps": 5,
            "supported_horizons": list(ml.forecaster.horizons),
            "validation_and_test_metrics": ml.forecaster.metrics_by_horizon,
            "limitations": [
                "Strictly uses exactly the latest 5 sequential readings ordered chronologically.",
                "Short horizons (+1 to +10 steps) are accurate because physical thermal/airflow inertia dominates.",
                "Long-horizon forecasts (>10 steps) are unsupported because future driver throttle/RPM demand is exogenous.",
            ],
        }

    @app.post("/api/v1/forecast", tags=["Forecasting"])
    def forecast_sensors(req: ForecastRequest) -> dict[str, Any]:
        ml.ensure_loaded()
        assert ml.forecaster is not None
        reading_ids_used: list[int] = []
        is_physical = req.input_mode == "physical_measurement"
        latest_physical_reading: dict[str, Any] | None = None

        if req.sequence is not None:
            if len(req.sequence) < 5:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Insufficient sequential history ({len(req.sequence)} row(s) from sequence). "
                        "At least 5 consecutive readings are required for forecasting."
                    ),
                )
            seq_to_use = req.sequence[-5:]
            input_timestamps = [item.recorded_at or utc_now_iso() for item in seq_to_use]

            if is_physical:
                seq_dicts = []
                for item in seq_to_use:
                    raw_dict = item.to_signal_dict()
                    audit = convert_and_audit_inputs(raw_dict, input_mode="physical_measurement")
                    seq_dicts.append(audit["converted_signals"])
                latest_physical_reading = seq_to_use[-1].to_signal_dict()
                source = "submitted_physical_sequence"
            else:
                for item in seq_to_use:
                    if getattr(item, "input_mode", None) == "physical_measurement":
                        raise HTTPException(
                            status_code=422,
                            detail=(
                                "Incompatible input mode: physical measurement readings cannot be used "
                                "for neural z-score forecasting without verified calibration parameters."
                            ),
                        )
                seq_dicts = [item.to_signal_dict() for item in seq_to_use]
                source = "submitted_demo_sequence"
        else:
            engine = db.get_engine(req.engine_id)
            if not engine:
                raise HTTPException(status_code=404, detail=f"Engine '{req.engine_id}' not found.")

            target_mode = "physical_measurement" if is_physical else "standardized_zscore"
            recent = db.get_recent_readings(
                req.engine_id,
                limit=5,
                input_mode=target_mode,
                exclude_benchmark=not req.include_benchmark,
            )
            if len(recent) < 5:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Insufficient sequential history ({len(recent)} row(s) from stored_engine_history in {target_mode} mode). "
                        f"At least 5 consecutive readings are required for forecasting (received {len(recent)})."
                    ),
                )
            if is_physical:
                seq_dicts = [r.get("converted_signals") or r["signals"] for r in recent]
                latest_physical_reading = recent[-1].get("raw_inputs") or recent[-1].get("signals")
                source = "stored_engine_physical_history"
            else:
                seq_dicts = [r["signals"] for r in recent]
                source = "stored_engine_history"
            input_timestamps = [r["recorded_at"] for r in recent]
            reading_ids_used = [r["id"] for r in recent]

        out = ml.forecast_with_projected_risk(seq_dicts)
        forecast_id: int | None = None

        if is_physical:
            phys_forecasts, audit_meta = convert_standardized_forecast_to_physical(out["forecasts"])
            combined_warnings = [*out["warnings"], *audit_meta.get("warnings", [])]
            if req.save_to_history:
                forecast_id = db.insert_forecast(
                    engine_id=req.engine_id,
                    history_rows_used=out["history_rows_used"],
                    horizons=out["horizons"],
                    forecasts=phys_forecasts,
                    projected_fault_risk=out["projected_fault_risk"],
                    warnings=combined_warnings,
                    source=source,
                    input_timestamps=input_timestamps,
                    reading_ids=reading_ids_used,
                )
            return {
                "engine_id": req.engine_id,
                "forecast_id": forecast_id,
                "input_mode": "physical_measurement",
                "source": source,
                "history_rows_used": out["history_rows_used"],
                "reading_ids_used": reading_ids_used,
                "input_timestamps": input_timestamps,
                "current_values": latest_physical_reading or {},
                "current_physical_values": latest_physical_reading or {},
                "horizons": out["horizons"],
                "forecasts": phys_forecasts,
                "physical_forecasts": phys_forecasts,
                "standardized_forecasts": out["forecasts"],
                "calibration_audit": audit_meta,
                "projected_fault_risk": out["projected_fault_risk"],
                "warnings": combined_warnings,
                "verifications": db.list_forecast_verifications(req.engine_id),
            }

        # Standardized Z-Score mode (preserved 100% unchanged)
        if req.save_to_history:
            forecast_id = db.insert_forecast(
                engine_id=req.engine_id,
                history_rows_used=out["history_rows_used"],
                horizons=out["horizons"],
                forecasts=out["forecasts"],
                projected_fault_risk=out["projected_fault_risk"],
                warnings=out["warnings"],
                source=source,
                input_timestamps=input_timestamps,
                reading_ids=reading_ids_used,
            )

        return {
            "engine_id": req.engine_id,
            "forecast_id": forecast_id,
            "input_mode": "standardized_zscore",
            "source": source,
            "history_rows_used": out["history_rows_used"],
            "reading_ids_used": reading_ids_used,
            "input_timestamps": input_timestamps,
            "verifications": db.list_forecast_verifications(req.engine_id),
            **out,
        }

    @app.get("/api/v1/forecast/history", tags=["Forecasting"])
    def list_forecast_history(
        engine_id: str | None = None,
        limit: int = Query(default=30, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        total, items = db.list_forecasts(engine_id=engine_id, limit=limit, offset=offset)
        return {"total": total, "limit": limit, "offset": offset, "items": items}

    @app.get("/api/v1/forecast/{engine_id}/verifications", tags=["Forecasting"])
    def get_forecast_verifications(engine_id: str) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        verifications = db.evaluate_and_record_forecast_verifications(engine_id)
        return {
            "engine_id": engine_id,
            "total_verifications": len(verifications),
            "verifications": verifications,
        }

    @app.delete("/api/v1/forecast/{forecast_id}", tags=["Forecasting"])
    def delete_forecast_record(
        forecast_id: int,
        engine_id: str | None = None,
    ) -> dict[str, Any]:
        existing = db.get_forecast_by_id(forecast_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Forecast run #{forecast_id} not found.")
        if engine_id and existing["engine_id"] != engine_id:
            raise HTTPException(
                status_code=400,
                detail=f"Forecast run #{forecast_id} does not belong to engine '{engine_id}'.",
            )
        deleted = db.delete_forecast(forecast_id, engine_id=engine_id)
        if not deleted:
            raise HTTPException(status_code=500, detail=f"Failed to delete forecast run #{forecast_id}.")
        return {
            "status": "deleted",
            "forecast_id": forecast_id,
            "engine_id": existing["engine_id"],
            "message": f"Successfully deleted forecast run #{forecast_id} for engine {existing['engine_id']}.",
        }

    @app.delete("/api/v1/forecast/verifications/{verification_id}", tags=["Forecasting"])
    def delete_forecast_verification_record(
        verification_id: int,
        engine_id: str | None = None,
    ) -> dict[str, Any]:
        existing = db.get_forecast_verification_by_id(verification_id)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Forecast verification #{verification_id} not found.")
        if engine_id and existing["engine_id"] != engine_id:
            raise HTTPException(
                status_code=400,
                detail=f"Forecast verification #{verification_id} does not belong to engine '{engine_id}'.",
            )
        deleted = db.delete_forecast_verification(verification_id, engine_id=engine_id)
        if not deleted:
            raise HTTPException(status_code=500, detail=f"Failed to delete forecast verification #{verification_id}.")
        return {
            "status": "deleted",
            "verification_id": verification_id,
            "forecast_id": existing.get("forecast_id"),
            "engine_id": existing["engine_id"],
            "message": f"Successfully deleted forecast verification #{verification_id} for engine {existing['engine_id']}.",
        }

    @app.get("/api/v1/rul", tags=["RUL"])
    def get_rul_capability() -> dict[str, Any]:
        return ml.get_rul_capability_payload()

    @app.post("/api/v1/rul", tags=["RUL"])
    def evaluate_rul_capability(req: RULRequest) -> dict[str, Any]:
        res_norm: float | None = None
        if req.reading is not None:
            pred = ml.predict_with_context(context_rows=[], latest_signals=req.reading.to_signal_dict())
            res_norm = pred["health_residual_norm"]
        else:
            _, preds = db.list_predictions(engine_id=req.engine_id, limit=1, offset=0)
            if preds:
                res_norm = preds[0]["health_residual_norm"]
        return {"engine_id": req.engine_id, **ml.get_rul_capability_payload(health_residual_norm=res_norm)}

    # ------------------------------------------------------------------
    # Reports & Analytics
    # ------------------------------------------------------------------
    @app.get("/api/v1/analytics/summary", tags=["Analytics"])
    def analytics_summary(
        engine_id: str | None = None,
        classification: str | None = None,
    ) -> dict[str, Any]:
        summary = db.get_analytics_summary(engine_id=engine_id, classification=classification)
        return {
            **summary,
            "engines": db.list_engines(),
            "rul_supported": False,
            "forecast_horizons_supported": list(ml.forecaster.horizons) if ml.forecaster else [],
        }

    @app.get("/api/v1/analytics/report/{engine_id}", tags=["Analytics"])
    def engine_diagnostic_report(engine_id: str) -> dict[str, Any]:
        engine = db.get_engine(engine_id)
        if not engine:
            raise HTTPException(status_code=404, detail=f"Engine '{engine_id}' not found.")
        recent = db.get_recent_readings(engine_id, limit=25)
        pred_total, preds = db.list_predictions(engine_id=engine_id, limit=20, offset=0)
        maint_total, maints = db.list_maintenance(engine_id=engine_id, limit=20, offset=0)
        diag_total, diags = db.list_sensor_diagnostic_runs(engine_id=engine_id, limit=10, offset=0)
        fc_total, fcs = db.list_forecasts(engine_id=engine_id, limit=10, offset=0)
        twin = ml.build_digital_twin_state(engine, recent, preds[0] if preds else None)
        twin["stream_audit"] = db.audit_sensor_stream(recent)

        return {
            "report_title": f"AutoGuard AI Diagnostic Report - {engine_id}",
            "generated_at": utc_now_iso(),
            "engine": engine,
            "digital_twin_snapshot": twin,
            "prediction_stats": {
                "total_predictions": pred_total,
                "recent_predictions": preds,
            },
            "sensor_diagnostic_stats": {
                "total_runs": diag_total,
                "recent_runs": diags,
            },
            "forecast_stats": {
                "total_forecasts": fc_total,
                "recent_forecasts": fcs,
            },
            "maintenance_stats": {
                "total_records": maint_total,
                "records": maints,
            },
            "rul_capability": ml.get_rul_capability_payload(
                health_residual_norm=preds[0]["health_residual_norm"] if preds else None
            ),
        }

    return app


app = create_app()

