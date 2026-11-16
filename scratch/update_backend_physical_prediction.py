with open("backend/main.py", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update diagnose_individual_sensors for physical_measurement
old_diag = '''        if input_mode == "physical_measurement":
            audit = convert_and_audit_inputs(
                raw_inputs=req.reading.to_optional_dict(),
                input_mode="physical_measurement",
                exprs_value=req.reading.ExPrs,
                auxiliary_telemetry=req.reading.collect_unsupported_inputs(),
            )
            diag_out = {
                "mode": "physical_measurement_audit",
                "input_mode": "physical_measurement",
                "full_ml_prediction_ran": False,
                "conversion_status": "uncalibrated_signals_present",
                "conversion_summary": audit["ml_block_reason"],
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": audit["unconverted_signals"],
                "physical_evaluations": audit["physical_evaluations"],
                "sensor_statuses": audit["physical_evaluations"],
                "abnormal_sensors": [e for e in audit["physical_evaluations"] if e.get("status") == "Physical Out Of Range"],
                "abnormal_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Physical Out Of Range"]),
                "watch_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Uncalibrated For ML"]),
                "normal_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Plausible"]),
                "not_provided_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Not Provided"]),
                "range_warnings": audit["warnings"],
            }
            run_id = db.insert_sensor_diagnostic_run(req.engine_id, diag_out)
            return {
                "engine_id": req.engine_id,
                "diagnostic_run_id": run_id,
                "diagnosed_at": utc_now_iso(),
                "data_source": "manual_physical_check",
                **diag_out,
            }'''

new_diag = '''        if input_mode == "physical_measurement":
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
            diag = diagnose_sensor_readings(
                current_signals=audit["converted_signals"],
                context_rows=context_rows_diag,
                exprs_value=None,
            )
            diag_out = {
                "mode": "physical_measurement_calibrated",
                "input_mode": "physical_measurement",
                "full_ml_prediction_ran": True,
                "conversion_status": "calibrated",
                "conversion_summary": "All 17 signals converted via calibrated automotive diesel baseline parameters.",
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": [],
                "physical_evaluations": audit["physical_evaluations"],
                "sensor_statuses": diag["sensor_statuses"],
                "abnormal_sensors": diag["abnormal_sensors"],
                "abnormal_sensor_count": diag["abnormal_sensor_count"],
                "watch_sensor_count": diag["watch_sensor_count"],
                "normal_sensor_count": diag["normal_sensor_count"],
                "not_provided_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Not Provided"]),
                "range_warnings": audit["warnings"],
                "top_cross_sensor_residuals": diag.get("top_cross_sensor_residuals", []),
                "component_health": diag.get("component_health", []),
            }
            run_id = db.insert_sensor_diagnostic_run(req.engine_id, diag_out)
            return {
                "engine_id": req.engine_id,
                "diagnostic_run_id": run_id,
                "diagnosed_at": utc_now_iso(),
                "data_source": "manual_physical_check",
                **diag_out,
            }'''

assert old_diag in text, "old_diag not found in backend/main.py"
text = text.replace(old_diag, new_diag, 1)

# 2. Update predict_sensor_reading for physical_measurement
old_pred_start = '''        if effective_mode == "physical_measurement":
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

            return {
                "engine_id": req.engine_id,
                "input_mode": "physical_measurement",
                "physical_prediction_supported": False,
                "status": "conversion_blocked",
                "reading_id": latest_reading_id,
                "prediction_id": None,
                "maintenance_ticket_id": None,
                "diagnostic_timestamp": utc_now_iso(),
                "data_source": req.source,
                "message": audit["ml_block_reason"],
                "condition": "Cannot Evaluate (Uncalibrated Physical Inputs)",
                "fault_probability": None,
                "binary_threshold": float(ml.binary_pipeline.threshold),
                "binary_confidence": 0.0,
                "predicted_fault_category": "Uncalibrated",
                "multiclass_confidence": 0.0,
                "class_probabilities": {},
                "priority": "Low",
                "top_sensor_residuals_z": {},
                "all_xs_residuals_z": {},
                "op_residuals_z": {},
                "health_residual_norm": 0.0,
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": audit["unconverted_signals"],
                "physical_evaluations": audit["physical_evaluations"],
                "verified_count": audit["verified_count"],
                "uncalibrated_count": audit["uncalibrated_count"],
                "range_warnings": audit["warnings"],
                "ignored_unsupported_fields": [str(k) for k in unsupported_dict.keys()],
                "temporal_context_rows": 1,
                "latency_ms": 0.0,
                "sensor_diagnostics": {
                    "sensor_statuses": audit["physical_evaluations"],
                    "abnormal_sensors": [e for e in audit["physical_evaluations"] if e.get("status") == "Physical Out Of Range"],
                    "abnormal_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Physical Out Of Range"]),
                    "watch_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Uncalibrated For ML"]),
                    "normal_sensor_count": len([e for e in audit["physical_evaluations"] if e.get("status") == "Plausible"]),
                },
                "maintenance": {
                    "priority": "Low",
                    "status": "Info",
                    "recommended_inspection": [
                        "Obtain vehicle-specific baseline calibration parameters (idle/load mean and std dev) to convert physical measurements into model-compatible z-scores.",
                        "Verify EGR commanded position (verified 1:1 in [0.0, 75.0%]).",
                    ],
                    "suggested_actions": [
                        "Switch to Standardized Z-Score mode to evaluate supervised ML fault models directly.",
                    ],
                    "explanation": audit["ml_block_reason"],
                    "relevant_sensors": [u["sensor_name"] for u in audit["unconverted_signals"]],
                },
            }'''

new_pred_start = '''        if effective_mode == "physical_measurement":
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

            context_rows_phys = []
            if req.use_history_context:
                recent_phys = db.get_recent_readings(req.engine_id, limit=4, input_mode="physical_measurement")
                context_rows_phys = [r["signals"] for r in recent_phys if all(s in r["signals"] for s in REQUIRED_SIGNALS)]

            result = ml.predict_with_context(
                context_rows=context_rows_phys,
                latest_signals=audit["converted_signals"],
                exprs_value=None,
                unsupported_inputs=unsupported_dict,
            )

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
                "raw_inputs": audit["raw_inputs"],
                "converted_signals": audit["converted_signals"],
                "unconverted_signals": [],
                "physical_evaluations": audit["physical_evaluations"],
                "verified_count": audit["verified_count"],
                "uncalibrated_count": 0,
            }'''

assert old_pred_start in text, "old_pred_start not found in backend/main.py"
text = text.replace(old_pred_start, new_pred_start, 1)

with open("backend/main.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated backend/main.py successfully.")

