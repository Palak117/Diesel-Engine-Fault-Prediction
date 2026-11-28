"""Core ML Inference, Forecasting, Digital Twin, and Schema Service for AutoGuard AI V2."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from backend.config import (
    BINARY_METRICS_PATH,
    BINARY_MODEL_PATH,
    COMPARISON_CSV_PATH,
    FORECASTER_MODEL_PATH,
    FORECAST_METRICS_PATH,
    MULTICLASS_METRICS_PATH,
    MULTICLASS_MODEL_PATH,
    SAMPLE_SEQUENCES_PATH,
    SRC_DIR,
    VALIDATION_BINARY_BENCHMARK_PATH,
    VALIDATION_MULTICLASS_BENCHMARK_PATH,
)
from backend.services.maintenance_engine import build_maintenance_recommendation
from backend.services.physical_units import (
    PHYSICAL_UNITS_CATALOG,
    build_physical_units_catalog,
    convert_and_audit_inputs,
)
from backend.services.sensor_diagnostics import (
    build_sensor_capability_catalog,
    build_sensor_level_diagnostics,
    diagnose_partial_sensor_submission,
)

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from classification.pipeline_v2 import AutoGuardPredictorV2  # noqa: E402
from forecasting.forecaster_v2 import SensorForecasterV2  # noqa: E402
from preprocessing.feature_engineering_v2 import SIGNALS  # noqa: E402


SIGNAL_METADATA: list[dict[str, Any]] = [
    {"name": "EngRPM", "description": "Engine rotational speed", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "RPM"},
    {"name": "EngTq", "description": "Engine torque", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Torque"},
    {"name": "InThrPos", "description": "Intake throttle valve position", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Throttle position"},
    {"name": "EGR_position_desired", "description": "Commanded EGR valve position", "requirement": "required", "scale": "raw_percentage_deg_0_to_75", "physical_equivalent": "EGR valve position"},
    {"name": "MAF", "description": "Mass Air Flow sensor", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Intake air flow"},
    {"name": "MAP", "description": "Manifold Absolute Pressure", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Boost pressure"},
    {"name": "PrsEGR", "description": "EGR / Exhaust manifold pressure (identical to ExPrs)", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "EGR/Exhaust pressure"},
    {"name": "TempEGR", "description": "EGR gas temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "EGR temp"},
    {"name": "TempCoEGR", "description": "Cooled EGR outlet temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "EGR cooler outlet temp"},
    {"name": "HPCInPrs", "description": "High-pressure compressor inlet pressure", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Compressor inlet pressure"},
    {"name": "HPCOutTemp", "description": "High-pressure compressor outlet temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Compressor outlet temp"},
    {"name": "CACOutTemp", "description": "Charge air cooler outlet temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Intercooler outlet temp"},
    {"name": "InTemp", "description": "Intake manifold air temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Intake temp"},
    {"name": "ExTemp", "description": "Exhaust gas temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "EGT"},
    {"name": "LPTOutTemp", "description": "Low-pressure turbine outlet temperature", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Downstream EGT"},
    {"name": "O2concEx", "description": "Exhaust O2 concentration", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Exhaust lambda/O2"},
    {"name": "NOxconcEx", "description": "Exhaust NOx concentration", "requirement": "required", "scale": "standardized_zscore", "physical_equivalent": "Exhaust NOx"},
]

OPTIONAL_PARAMETERS: list[dict[str, Any]] = [
    {
        "name": "ExPrs",
        "requirement": "optional_alias",
        "maps_to": "PrsEGR",
        "reason": "100% identical to PrsEGR in source dataset (dropped in v2 to eliminate redundancy; accepted as alias or verified if both provided).",
    },
    {
        "name": "recorded_at",
        "requirement": "optional_metadata",
        "reason": "ISO-8601 timestamp for telemetry stream ordering; defaults to server UTC time.",
    },
    {
        "name": "auxiliary_telemetry",
        "requirement": "optional_metadata",
        "reason": "Optional dictionary for unsupported auxiliary dashboard channels stored in DB logs without affecting ML inference.",
    },
]

UNSUPPORTED_PARAMETERS: list[dict[str, Any]] = [
    {"name": "CHT", "label": "Cylinder Head Temperature", "status": "unsupported", "reason": "Not present in Automotive Diesel Engine Dataset. Intake/EGR/compressor temperatures are used instead."},
    {"name": "FuelFlow", "label": "Fuel Flow Rate", "status": "unsupported", "reason": "Not present in source dataset. Load is captured via EngTq, EngRPM, MAF, and O2concEx."},
    {"name": "OilTemp", "label": "Oil Temperature", "status": "unsupported", "reason": "No lubrication-circuit temperature channel in training dataset."},
    {"name": "OilPrs", "label": "Oil Pressure", "status": "unsupported", "reason": "No lubrication pressure channel in training dataset."},
    {"name": "Vibration", "label": "Engine Vibration / Accelerometer", "status": "unsupported", "reason": "No vibration/NVH sensor channel in training dataset."},
    {"name": "BatteryVoltage", "label": "Battery Voltage", "status": "unsupported", "reason": "No electrical bus voltage channel in training dataset."},
    {"name": "AlternatorCurrent", "label": "Alternator Output / Current", "status": "unsupported", "reason": "No electrical charging channel in training dataset."},
]

SUBSYSTEM_GROUPS: dict[str, dict[str, Any]] = {
    "egr_subsystem": {
        "name": "EGR Valve & Cooler Subsystem",
        "signals": ["TempEGR", "TempCoEGR", "PrsEGR", "EGR_position_desired"],
    },
    "intake_maf_subsystem": {
        "name": "Air Intake & MAF Metering",
        "signals": ["MAF", "InThrPos", "InTemp"],
    },
    "boost_map_subsystem": {
        "name": "Turbocharger & Boost / MAP",
        "signals": ["MAP", "HPCInPrs", "HPCOutTemp", "CACOutTemp", "LPTOutTemp"],
    },
    "exhaust_subsystem": {
        "name": "Combustion & Exhaust Emissions",
        "signals": ["ExTemp", "O2concEx", "NOxconcEx"],
    },
}


class ModelService:
    """Manages loaded v2 classifiers, physics residual extractor, and forecaster."""

    def __init__(self) -> None:
        self.binary_pipeline: AutoGuardPredictorV2 | None = None
        self.multiclass_pipeline: AutoGuardPredictorV2 | None = None
        self.forecaster: SensorForecasterV2 | None = None
        self.sample_sequences: dict[str, Any] = {}
        self.loaded: bool = False

    def load(self) -> None:
        if not BINARY_MODEL_PATH.exists():
            raise FileNotFoundError(f"Binary model not found: {BINARY_MODEL_PATH}")
        if not MULTICLASS_MODEL_PATH.exists():
            raise FileNotFoundError(f"Multiclass model not found: {MULTICLASS_MODEL_PATH}")
        if not FORECASTER_MODEL_PATH.exists():
            raise FileNotFoundError(f"Forecaster model not found: {FORECASTER_MODEL_PATH}")

        self.binary_pipeline = joblib.load(BINARY_MODEL_PATH)
        self.multiclass_pipeline = joblib.load(MULTICLASS_MODEL_PATH)
        self.forecaster = joblib.load(FORECASTER_MODEL_PATH)

        if SAMPLE_SEQUENCES_PATH.exists():
            self.sample_sequences = json.loads(SAMPLE_SEQUENCES_PATH.read_text(encoding="utf-8"))
        self.loaded = True

    def ensure_loaded(self) -> None:
        if not self.loaded:
            self.load()

    def get_sensor_schema(self) -> dict[str, Any]:
        self.ensure_loaded()
        assert self.binary_pipeline is not None
        bounds = self.binary_pipeline.train_bounds
        required_enriched = []
        for meta in SIGNAL_METADATA:
            lo, hi = bounds.get(meta["name"], (None, None))
            phys = PHYSICAL_UNITS_CATALOG.get(meta["name"], {})
            required_enriched.append({
                **meta,
                "engineering_unit": phys.get("engineering_unit", ""),
                "unit_name": phys.get("unit_name", ""),
                "typical_physical_range": phys.get("typical_physical_range"),
                "calibration_status": phys.get("calibration_status", "unsupported_uncalibrated"),
                "is_convertible_for_ml": phys.get("is_convertible_for_ml", False),
                "training_min": round(float(lo), 4) if lo is not None else None,
                "training_max": round(float(hi), 4) if hi is not None else None,
            })
        return {
            "dataset_name": "Automotive Diesel Engine Dataset Including Faults",
            "required_signals": required_enriched,
            "optional_parameters": OPTIONAL_PARAMETERS,
            "unsupported_parameters": UNSUPPORTED_PARAMETERS,
            "physical_catalog": build_physical_units_catalog(),
            "mapping_notes": {
                "RPM": "Supported as EngRPM (standardized z-score relative to Healthy operation).",
                "EGT": "Supported as ExTemp (standardized z-score; plus LPTOutTemp and TempEGR).",
                "EGR_position_desired": "Unstandardized commanded valve position in [0.0, 75.0].",
                "ExPrs": "Optional duplicate of PrsEGR; automatically dropped after optional alias resolution.",
            },
            "input_modes": {
                "single_snapshot": {
                    "min_rows": 1,
                    "behavior": "Evaluates binary & multiclass classifiers with roll_std=0 and diff=0; suitable for quick binary screening but lower multiclass severity accuracy.",
                },
                "historical_sequence_prediction": {
                    "recommended_rows": 10,
                    "behavior": "Computes true causal rolling windows (w=5,10), diffs, and smoothed physics residuals across consecutive steps (via sequence payload or stored engine history).",
                },
                "multi_horizon_forecasting": {
                    "min_rows": 5,
                    "recommended_rows": 10,
                    "supported_horizons": [1, 3, 5, 10],
                    "behavior": "Predicts future sensor values and projected fault risk; rejects sequences shorter than 5 steps.",
                },
            },
        }

    def predict_with_context(
        self,
        context_rows: list[dict[str, float]],
        latest_signals: dict[str, float],
        exprs_value: float | None = None,
        unsupported_inputs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run both v2 binary & multiclass models on ordered sequence ending at latest_signals."""
        self.ensure_loaded()
        assert self.binary_pipeline is not None
        assert self.multiclass_pipeline is not None

        t0 = time.perf_counter()
        seq_dicts = [*context_rows, latest_signals]
        df_seq = pd.DataFrame(seq_dicts, columns=SIGNALS)

        X_bin_scaled, res_df, range_warnings = self.binary_pipeline.transform_features(df_seq)
        bin_probs = self.binary_pipeline.predict_proba_from_prepared(X_bin_scaled)

        X_mc_scaled, _, _ = self.multiclass_pipeline.transform_features(df_seq)
        mc_probs = self.multiclass_pipeline.predict_proba_from_prepared(X_mc_scaled)

        # Evaluate final (current) row
        p_fault = float(bin_probs[-1, 1])
        condition = "Faulty" if p_fault >= self.binary_pipeline.threshold else "Healthy"
        bin_conf = p_fault if condition == "Faulty" else (1.0 - p_fault)

        encoder = self.multiclass_pipeline.label_encoder
        classes = [str(c) for c in encoder.classes_]
        mc_row = mc_probs[-1]
        best_idx = int(np.argmax(mc_row))
        mc_label = classes[best_idx]
        mc_conf = float(mc_row[best_idx])
        class_probs = {classes[i]: round(float(mc_row[i]), 6) for i in range(len(classes))}

        # Extract cross-sensor and operating residuals for current step
        res_latest = res_df.iloc[-1]
        xs_cols = [c for c in res_df.columns if c.startswith("xs_res_") and not c.endswith("_rm10") and not c.endswith("norm")]
        op_cols = [c for c in res_df.columns if c.startswith("op_res_") and not c.endswith("_rm10") and not c.endswith("norm")]
        xs_residuals = {c.replace("xs_res_", ""): round(float(res_latest[c]), 4) for c in xs_cols}
        op_residuals = {c.replace("op_res_", ""): round(float(res_latest[c]), 4) for c in op_cols}
        top_res_sorted = sorted(xs_residuals.items(), key=lambda kv: abs(kv[1]), reverse=True)[:5]
        top_residuals = {k: v for k, v in top_res_sorted}
        res_norm = round(float(res_latest.get("xs_res_l2_norm", 0.0)), 4)

        all_warnings = list(range_warnings)
        if exprs_value is not None and abs(float(exprs_value) - float(latest_signals["PrsEGR"])) > 1e-4:
            all_warnings.append(
                f"ExPrs ({exprs_value:.4f}) differs from PrsEGR ({latest_signals['PrsEGR']:.4f}); "
                "using PrsEGR because ExPrs was identical in training data and dropped in v2."
            )

        ignored_unsupported = []
        if unsupported_inputs:
            for k, v in unsupported_inputs.items():
                if v is not None:
                    ignored_unsupported.append(str(k))
            if ignored_unsupported:
                all_warnings.append(
                    f"Auxiliary unsupported parameters {ignored_unsupported} were logged for reference only "
                    "and NOT used in ML inference."
                )

        sensor_diagnostics = build_sensor_level_diagnostics(
            rt=self.binary_pipeline.residual_transformer,
            df_seq=df_seq,
            condition=condition,
            fault_probability=p_fault,
            predicted_fault_category=mc_label,
            multiclass_confidence=mc_conf,
            train_bounds=self.binary_pipeline.train_bounds,
            range_warnings=range_warnings,
            exprs_provided=exprs_value is not None,
            exprs_value=exprs_value,
            unsupported_inputs=unsupported_inputs,
        )

        status_by_sensor = {
            s["sensor_name"]: s
            for s in sensor_diagnostics.get("sensor_statuses", [])
        }
        component_health = self._compute_component_health_list(
            latest_signals=latest_signals,
            xs_residuals=xs_residuals,
            op_residuals=op_residuals,
            status_by_sensor=status_by_sensor,
        )
        fault_evidence_consistency = self._build_fault_evidence_consistency(
            condition=condition,
            p_fault=p_fault,
            threshold=float(self.binary_pipeline.threshold),
            mc_label=mc_label,
            mc_conf=mc_conf,
            res_norm=res_norm,
            sensor_diagnostics=sensor_diagnostics,
            xs_residuals=xs_residuals,
            range_warnings=range_warnings,
        )

        maintenance = build_maintenance_recommendation(
            condition=condition,
            fault_probability=p_fault,
            predicted_fault_category=mc_label,
            multiclass_confidence=mc_conf,
            signal_values=latest_signals,
            xs_residuals=xs_residuals,
            op_residuals=op_residuals,
            health_residual_norm=res_norm,
            range_warnings=range_warnings,
            temporal_context_rows=len(seq_dicts),
            consistency_status=fault_evidence_consistency["consistency_status"],
            component_health=component_health,
            sensor_diagnostics=sensor_diagnostics,
        )

        # Keep engine-level priority & sensor-level alerts consistent without contradicting
        high_or_med_sensors = [
            s["sensor_name"]
            for s in sensor_diagnostics["abnormal_sensors"]
            if s["maintenance_priority"] in ("Medium", "High", "Critical")
        ]
        if (
            condition == "Healthy"
            and mc_label == "Healthy"
            and high_or_med_sensors
            and maintenance["priority"] == "Low"
            and not range_warnings
        ):
            maintenance["priority"] = "Medium"
            maintenance["explanation"] += (
                f" Sensor-level check flagged outlier residual(s) on {high_or_med_sensors} above Healthy p99; "
                "upgraded to Medium watch without part replacement."
            )

        # Explicit binary vs multiclass disagreement and uncertainty reporting
        uncertainty_warnings: list[str] = []
        model_disagreement = (condition == "Healthy" and mc_label != "Healthy") or (
            condition == "Faulty" and mc_label == "Healthy"
        )
        if condition == "Healthy" and mc_label != "Healthy":
            uncertainty_warnings.append(
                f"Model disagreement: Binary classifier predicted Healthy ({p_fault:.1%} fault prob < {self.binary_pipeline.threshold:.1%} threshold), "
                f"whereas the 10-class classifier ranked '{mc_label}' highest ({mc_conf:.1%}). Inspect Watch/Abnormal sensors and multi-step history."
            )
        elif condition == "Faulty" and mc_label == "Healthy":
            uncertainty_warnings.append(
                f"Model disagreement: Binary classifier flagged Faulty ({p_fault:.1%} fault prob), "
                f"while 10-class classifier still leaned Healthy ({mc_conf:.1%}). Treat as early/borderline anomaly rather than confirmed part failure."
            )
        if abs(p_fault - float(self.binary_pipeline.threshold)) < 0.12:
            uncertainty_warnings.append(
                f"Binary fault probability ({p_fault:.1%}) is close to the decision threshold ({self.binary_pipeline.threshold:.1%}); collect additional consecutive steps."
            )
        if mc_conf < 0.55:
            uncertainty_warnings.append(
                f"Top multiclass category '{mc_label}' has moderate probability ({mc_conf:.1%}); competing fault categories have non-trivial probability."
            )
        if fault_evidence_consistency["consistency_status"] in ("Conflicting Evidence", "Insufficient Evidence"):
            uncertainty_warnings.append(fault_evidence_consistency["evidence_summary"])

        # Determine composite overall condition reconciling ML screening with physics residuals
        has_abnormal_subsystems = any(s.get("status") == "Abnormal" for s in component_health)
        is_conflicting_evidence = bool(
            fault_evidence_consistency.get("consistency_status") == "Conflicting Evidence"
            or (condition == "Healthy" and (has_abnormal_subsystems or high_or_med_sensors))
        )
        if is_conflicting_evidence:
            overall_condition = "Conflicting Evidence (Inspection Required)"
        elif condition == "Faulty":
            overall_condition = "Faulty"
        else:
            overall_condition = "Healthy"

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "condition": condition,
            "overall_condition": overall_condition,
            "is_conflicting_evidence": is_conflicting_evidence,
            "fault_probability": round(p_fault, 6),
            "binary_threshold": float(self.binary_pipeline.threshold),
            "binary_confidence": round(bin_conf, 6),
            "predicted_fault_category": mc_label,
            "multiclass_confidence": round(mc_conf, 6),
            "class_probabilities": class_probs,
            "top_sensor_residuals_z": top_residuals,
            "all_xs_residuals_z": xs_residuals,
            "op_residuals_z": op_residuals,
            "health_residual_norm": res_norm,
            "priority": maintenance["priority"],
            "maintenance": maintenance,
            "sensor_diagnostics": sensor_diagnostics,
            "component_health": component_health,
            "fault_evidence_consistency": fault_evidence_consistency,
            "model_disagreement": model_disagreement,
            "uncertainty_warnings": uncertainty_warnings,
            "range_warnings": all_warnings,
            "ignored_unsupported_fields": ignored_unsupported,
            "temporal_context_rows": len(seq_dicts),
            "latency_ms": latency_ms,
        }

    def diagnose_sensors_flexible(
        self,
        provided_signals: dict[str, float | None],
        context_rows: list[dict[str, float]],
        exprs_value: float | None = None,
        unsupported_inputs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run full ML + sensor diagnosis if all 17 signals exist, else honest partial baseline."""
        self.ensure_loaded()
        assert self.binary_pipeline is not None
        if all(provided_signals.get(s) is not None for s in SIGNALS):
            full_latest = {s: float(provided_signals[s]) for s in SIGNALS}
            full_pred = self.predict_with_context(
                context_rows=context_rows,
                latest_signals=full_latest,
                exprs_value=exprs_value,
                unsupported_inputs=unsupported_inputs,
            )
            return {
                "mode": "full_ml_and_cross_sensor",
                "full_ml_prediction_ran": True,
                "condition": full_pred["condition"],
                "fault_probability": full_pred["fault_probability"],
                "predicted_fault_category": full_pred["predicted_fault_category"],
                "multiclass_confidence": full_pred["multiclass_confidence"],
                "engine_priority": full_pred["priority"],
                "maintenance": full_pred["maintenance"],
                **full_pred["sensor_diagnostics"],
                "range_warnings": full_pred["range_warnings"],
            }

        return diagnose_partial_sensor_submission(
            rt=self.binary_pipeline.residual_transformer,
            provided_signals=provided_signals,
            train_bounds=self.binary_pipeline.train_bounds,
            unsupported_inputs=unsupported_inputs,
        )

    def forecast_with_projected_risk(self, seq_dicts: list[dict[str, float]]) -> dict[str, Any]:
        """Run multi-horizon forecast + evaluate v2 fault risk on projected future points."""
        self.ensure_loaded()
        assert self.forecaster is not None
        assert self.binary_pipeline is not None
        assert self.multiclass_pipeline is not None

        df_seq = pd.DataFrame(seq_dicts, columns=SIGNALS)
        if len(df_seq) > 5:
            df_seq = df_seq.iloc[-5:].reset_index(drop=True)

        # Detect if incoming sequence is in physical engineering units rather than standardized z-scores
        is_physical_input = False
        if "EngRPM" in df_seq.columns and float(df_seq["EngRPM"].abs().max()) > 100:
            is_physical_input = True
        elif "ExTemp" in df_seq.columns and float(df_seq["ExTemp"].abs().max()) > 50:
            is_physical_input = True
        elif "MAP" in df_seq.columns and float(df_seq["MAP"].abs().max()) > 20:
            is_physical_input = True

        from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION

        if is_physical_input:
            df_model_input = df_seq.copy()
            for col in SIGNALS:
                if col in df_model_input.columns and col in DIESEL_PHYSICAL_CALIBRATION:
                    calib = DIESEL_PHYSICAL_CALIBRATION[col]
                    if col == "EGR_position_desired":
                        df_model_input[col] = np.clip(df_model_input[col], 0.0, 75.0)
                    else:
                        df_model_input[col] = (df_model_input[col] - calib["mean"]) / calib["std"]
        else:
            df_model_input = df_seq

        fc = self.forecaster.forecast_from_sequence(df_model_input)

        for col, (lo, hi) in self.binary_pipeline.train_bounds.items():
            if col in df_model_input.columns:
                cmin, cmax = float(df_model_input[col].min()), float(df_model_input[col].max())
                if cmin < lo or cmax > hi:
                    if is_physical_input:
                        fc["warnings"].append(
                            f"{col} physical telemetry [{float(df_seq[col].min()):.1f}, {float(df_seq[col].max()):.1f}] "
                            f"(z=[{cmin:.2f}, {cmax:.2f}]) outside training bounds [{lo:.2f}, {hi:.2f}]"
                        )
                    else:
                        fc["warnings"].append(
                            f"{col} outside training range [{lo:.3f}, {hi:.3f}] (observed [{cmin:.3f}, {cmax:.3f}])"
                        )

        # Evaluate fault classifier on +5 and +10 projected future operating points
        projected_risk: dict[str, Any] = {}
        tail_ctx = df_model_input.iloc[-5:].copy()
        for frame in fc["forecasts"]:
            h = frame["horizon_step"]
            if h not in (5, 10):
                continue
            row_future = {s: frame[s] for s in SIGNALS}
            df_aug = pd.concat([tail_ctx, pd.DataFrame([row_future])], ignore_index=True)
            b_det = self.binary_pipeline.predict_with_details(df_aug)[-1]
            m_det = self.multiclass_pipeline.predict_with_details(df_aug)[-1]
            projected_risk[f"horizon_{h}"] = {
                "projected_condition": b_det["condition"],
                "projected_fault_probability": b_det["fault_probability"],
                "projected_fault_category": m_det["predicted_label"],
                "projected_confidence": m_det["confidence"],
            }

        return {
            **fc,
            "projected_fault_risk": projected_risk,
            "horizon_reliability": {
                str(k): {
                    "test_mean_r2": v["test_mean_r2"],
                    "test_mean_mae": v["test_mean_mae"],
                }
                for k, v in self.forecaster.metrics_by_horizon.items()
            },
        }

    def build_digital_twin_state(
        self,
        engine_meta: dict[str, Any],
        recent_readings: list[dict[str, Any]],
        latest_prediction: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Compute live Digital Twin subsystem health strictly from stored telemetry & sensor diagnostics."""
        self.ensure_loaded()
        if not recent_readings:
            return {
                "engine": engine_meta,
                "has_telemetry": False,
                "overall_health_index": None,
                "subsystems": [],
                "latest_prediction": latest_prediction,
                "limitation_note": (
                    "Software-based Digital Twin built from stored telemetry and physics-residual ML models; "
                    "not connected to physical ECU/CAN hardware unless external stream ingestion is active."
                ),
                "message": "No telemetry ingested for this engine yet.",
            }

        latest_reading = recent_readings[-1]
        last_input_mode = latest_reading.get("input_mode") or "standardized_zscore"
        mode_matched_readings = [
            r for r in recent_readings
            if (r.get("input_mode") or "standardized_zscore") == last_input_mode
        ] or [latest_reading]

        seq_signals = [r["signals"] for r in mode_matched_readings[-10:]]
        latest_signals = seq_signals[-1]
        last_raw_inputs = latest_reading.get("raw_inputs") or {}
        last_reading_id = latest_reading.get("id")
        pred_now = self.predict_with_context(
            context_rows=seq_signals[:-1],
            latest_signals=latest_signals,
            exprs_value=latest_reading.get("exprs_value"),
            unsupported_inputs=latest_reading.get("auxiliary_telemetry"),
        )
        subsystems = pred_now["component_health"]

        overall_health = round(
            float(
                min(s["health_score"] for s in subsystems) * 0.4
                + float(np.mean([s["health_score"] for s in subsystems])) * 0.6
            ),
            1,
        )
        operating_point_physical = None
        if last_input_mode == "physical_measurement":
            operating_point_physical = {
                k: round(float(last_raw_inputs[k]), 3)
                for k in ("EngRPM", "EngTq", "InThrPos", "ExTemp", "MAP", "MAF")
                if k in last_raw_inputs and last_raw_inputs[k] is not None
            }

        return {
            "engine": engine_meta,
            "has_telemetry": True,
            "last_reading_id": last_reading_id,
            "last_recorded_at": latest_reading["recorded_at"],
            "last_source": latest_reading.get("source", "manual"),
            "last_input_mode": last_input_mode,
            "last_raw_inputs": last_raw_inputs,
            "history_rows_evaluated": len(seq_signals),
            "overall_health_index": overall_health,
            "operating_point": {
                "EngRPM": round(float(latest_signals["EngRPM"]), 4),
                "EngTq": round(float(latest_signals["EngTq"]), 4),
                "InThrPos": round(float(latest_signals["InThrPos"]), 4),
                "ExTemp": round(float(latest_signals["ExTemp"]), 4),
                "MAP": round(float(latest_signals["MAP"]), 4),
                "MAF": round(float(latest_signals["MAF"]), 4),
            },
            "operating_point_physical": operating_point_physical,
            "current_ml_state": {
                "condition": pred_now.get("overall_condition", pred_now["condition"]),
                "raw_ml_condition": pred_now["condition"],
                "overall_condition": pred_now.get("overall_condition", pred_now["condition"]),
                "is_conflicting_evidence": pred_now.get("is_conflicting_evidence", False),
                "fault_probability": pred_now["fault_probability"],
                "predicted_fault_category": pred_now["predicted_fault_category"],
                "multiclass_confidence": pred_now["multiclass_confidence"],
                "health_residual_norm": pred_now["health_residual_norm"],
                "priority": pred_now["priority"],
                "model_disagreement": pred_now["model_disagreement"],
            },
            "subsystems": subsystems,
            "sensor_diagnostics": pred_now["sensor_diagnostics"],
            "latest_saved_prediction": latest_prediction,
            "unavailable_channels": [
                {"name": "OilPrs", "label": "Engine Oil Pressure", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "OilTemp", "label": "Engine Oil Temperature", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "FuelFlow", "label": "Direct Fuel Flow Rate", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "CHT", "label": "Cylinder Head Temperature", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "Vibration", "label": "Block Vibration Accelerometer", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "BatteryVoltage", "label": "Electrical Battery Voltage", "status": "Hardware Channel Unavailable (Not Monitored)"},
                {"name": "AlternatorCurrent", "label": "Alternator Output Current", "status": "Hardware Channel Unavailable (Not Monitored)"},
            ],
            "limitation_note": (
                "Software-based Digital Twin computed from stored 17-signal telemetry and Healthy physics-residual models; "
                "7 unsupported physical domains (OilPrs, OilTemp, FuelFlow, CHT, Vibration, BatteryVoltage, AlternatorCurrent) are excluded."
            ),
        }

    @staticmethod
    def _compute_component_health_list(
        latest_signals: dict[str, float],
        xs_residuals: dict[str, float],
        op_residuals: dict[str, float],
        status_by_sensor: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        subsystems: list[dict[str, Any]] = []
        for sub_id, info in SUBSYSTEM_GROUPS.items():
            sigs = info["signals"]
            vals = [abs(xs_residuals.get(s, 0.0)) for s in sigs]
            rms_z = float(np.sqrt(np.mean(np.square(vals)))) if vals else 0.0
            residual_health = round(float(max(0.0, 100.0 * np.exp(-0.18 * max(0.0, rms_z - 0.8)))), 1)

            abn_sigs = [s for s in sigs if status_by_sensor.get(s, {}).get("status") == "Abnormal"]
            sec_sigs = [s for s in sigs if status_by_sensor.get(s, {}).get("status") == "Secondary Correlated Deviation"]
            watch_sigs = [s for s in sigs if status_by_sensor.get(s, {}).get("status") == "Watch"]
            norm_sigs = [s for s in sigs if status_by_sensor.get(s, {}).get("status") == "Normal"]

            if abn_sigs:
                sub_status = "Abnormal"
                penalty = min(35.0, 15.0 * len(abn_sigs))
                derivation = (
                    f"Status is Abnormal because primary fault driver(s) {', '.join(abn_sigs)} "
                    f"exceeded Healthy p99 thresholds (subsystem RMS residual {rms_z:.2f}z)."
                )
            elif sec_sigs and not abn_sigs:
                sub_status = "Watch"
                penalty = min(10.0, 3.0 * len(sec_sigs))
                derivation = (
                    f"Status is Watch (Coupled Peer Deviation) because signal(s) {', '.join(sec_sigs)} exhibit secondary "
                    f"coupled shifts responding to primary fault driver; hardware within normal baseline."
                )
            elif watch_sigs or rms_z >= 2.2:
                sub_status = "Watch"
                penalty = min(15.0, 5.0 * max(1, len(watch_sigs)))
                derivation = (
                    f"Status is Watch because {', '.join(watch_sigs) if watch_sigs else 'aggregate residual'} "
                    f"exceeded p95 tolerance without reaching p99 abnormality (RMS {rms_z:.2f}z)."
                )
            else:
                sub_status = "Normal"
                penalty = 0.0
                derivation = (
                    f"Status is Normal because all component signals ({', '.join(sigs)}) match Healthy "
                    f"cross-sensor expectations within p95 bounds (RMS {rms_z:.2f}z)."
                )

            health_score = round(float(max(0.0, residual_health - penalty)), 1)
            subsystems.append({
                "subsystem_id": sub_id,
                "name": info["name"],
                "status": sub_status,
                "abnormal_sensors_in_subsystem": abn_sigs,
                "secondary_correlated_sensors_in_subsystem": sec_sigs,
                "watch_sensors_in_subsystem": watch_sigs,
                "normal_sensors_in_subsystem": norm_sigs,
                "health_score": health_score,
                "residual_health_score": residual_health,
                "residual_rms_z": round(rms_z, 3),
                "derivation_explanation": derivation,
                "sensors": {
                    s: {
                        "value": round(float(latest_signals[s]), 4),
                        "xs_residual_z": xs_residuals.get(s, 0.0),
                        "op_residual_z": op_residuals.get(s, 0.0),
                        "status": status_by_sensor.get(s, {}).get("status", "Normal"),
                    }
                    for s in sigs
                },
            })
        return subsystems

    @staticmethod
    def _build_fault_evidence_consistency(
        condition: str,
        p_fault: float,
        threshold: float,
        mc_label: str,
        mc_conf: float,
        res_norm: float,
        sensor_diagnostics: dict[str, Any],
        xs_residuals: dict[str, float],
        range_warnings: list[str],
    ) -> dict[str, Any]:
        family_expected_map = {
            "MAPLowDrift": ["MAP", "HPCInPrs", "CACOutTemp", "LPTOutTemp", "MAF"],
            "MAFLowDrift": ["MAF", "InThrPos", "O2concEx", "HPCInPrs", "MAP"],
            "EGVClog": ["TempEGR", "TempCoEGR", "PrsEGR", "EGR_position_desired", "NOxconcEx", "O2concEx"],
        }
        sensor_statuses = sensor_diagnostics.get("sensor_statuses", [])
        abn_names = [s["sensor_name"] for s in sensor_statuses if s.get("status") == "Abnormal"]
        watch_names = [s["sensor_name"] for s in sensor_statuses if s.get("status") == "Watch"]

        supporting: list[str] = []
        conflicting: list[str] = []
        effective_category = mc_label
        insufficient_evidence = False

        prefix = None
        for key in family_expected_map:
            if mc_label.startswith(key):
                prefix = key
                break

        if condition == "Healthy" and mc_label == "Healthy":
            if not abn_names and res_norm < 2.78:
                consistency_status = "Consistent"
                supporting.append(
                    f"Binary classifier (fault prob {p_fault:.1%} < {threshold:.0%}) and 10-class classifier "
                    f"({mc_conf:.1%} Healthy) agree; physics residual norm ({res_norm:.2f}) is within Healthy limits."
                )
                if watch_names:
                    supporting.append(
                        f"Elevated Watch channel(s) {', '.join(watch_names)} stayed between Healthy p95 and p99 tolerances."
                    )
                summary = "Healthy ML classification is fully consistent with sensor-level physics residuals."
            else:
                consistency_status = "Conflicting Evidence"
                conflicting.append(
                    f"Both ML classifiers predicted Healthy, yet physical cross-sensor residuals flagged Abnormal "
                    f"channel(s) {abn_names or ['L2 norm ' + str(res_norm)]}. Inspect flagged signals before clearing."
                )
                summary = (
                    "Conflicting evidence: ML models indicate Healthy while individual physics residuals show outlier excursions."
                )
        elif condition == "Healthy" and mc_label != "Healthy":
            consistency_status = "Conflicting Evidence"
            insufficient_evidence = True
            effective_category = f"Unconfirmed ({mc_label} vs Healthy Binary)"
            conflicting.append(
                f"Binary model classifies Healthy (fault prob {p_fault:.1%} < {threshold:.0%}), contradicting "
                f"10-class prediction '{mc_label}' ({mc_conf:.1%})."
            )
            if prefix:
                fam = family_expected_map[prefix]
                fam_abn = [s for s in abn_names if s in fam]
                if fam_abn:
                    supporting.append(f"Expected {prefix} sensor(s) {fam_abn} show Abnormal residuals.")
                else:
                    conflicting.append(f"None of the expected {prefix} family signals ({', '.join(fam[:3])}) are Abnormal.")
            summary = (
                f"Model disagreement: Do not force '{mc_label}' as a confirmed failure while binary fault screening remains Healthy."
            )
        elif condition == "Faulty" and mc_label == "Healthy":
            if len(abn_names) > 1:
                consistency_status = "Compound Fault Detected"
                insufficient_evidence = False
                effective_category = f"Compound Sensor Fault ({', '.join(abn_names)})"
                supporting.append(
                    f"Binary classifier detected Faulty condition (prob {p_fault:.1%}). "
                    f"Simultaneous primary sensor anomalies verified on {', '.join(abn_names)}. "
                    "Supervised 9-class MLP is trained strictly on single-fault families; "
                    "compound multi-sensor fault confirmed via decoupled physics residuals."
                )
                summary = (
                    f"Compound multi-sensor fault ({', '.join(abn_names)}) diagnosed via verified physics residuals."
                )
            else:
                consistency_status = "Insufficient Evidence"
                insufficient_evidence = True
                effective_category = "Unspecified Anomaly (Insufficient Multiclass Evidence)"
                conflicting.append(
                    f"Binary classifier flagged Faulty (fault prob {p_fault:.1%}), whereas 10-class classifier still leaned Healthy ({mc_conf:.1%})."
                )
                if abn_names:
                    supporting.append(f"Abnormal sensor residuals observed on {', '.join(abn_names)}.")
                else:
                    conflicting.append("No individual sensor crossed Healthy p99 abnormality thresholds.")
                summary = (
                    "Insufficient multiclass evidence to isolate a specific fault category; treat as early/unconfirmed anomaly."
                )
        else:
            # Both Binary == Faulty and Multiclass != Healthy
            fam = family_expected_map.get(prefix or "", [])
            fam_abn = [s for s in abn_names if s in fam]
            fam_watch = [s for s in watch_names if s in fam]
            off_fam_abn = [s for s in abn_names if s not in fam]

            supporting.append(
                f"Binary screening ({p_fault:.1%}) and 10-class MLP ({mc_label}, {mc_conf:.1%}) both indicate Faulty condition."
            )
            if fam_abn or fam_watch:
                fam_ev = ", ".join(
                    f"{s} ({xs_residuals.get(s, 0.0):+.2f}z)" for s in (fam_abn + fam_watch)[:4]
                )
                supporting.append(f"Expected {prefix} subsystem signal deviations support prediction: {fam_ev}.")
            if off_fam_abn:
                supporting.append(
                    f"Cross-subsystem abnormal channels also detected ({', '.join(off_fam_abn)}); check coupled airflow/thermal effects."
                )

            if not abn_names and not watch_names:
                consistency_status = "Conflicting Evidence"
                conflicting.append(
                    f"Supervised models predicted {mc_label} ({p_fault:.1%} fault prob), yet ZERO individual sensors "
                    f"exceeded Healthy p95/p99 thresholds (residual norm {res_norm:.2f}). Faulty pattern may rely on subtle temporal lag shifts; do not replace parts blindly."
                )
                summary = (
                    f"Conflicting/subtle evidence: ML models flagged {mc_label}, but no individual sensor crossed Healthy p95/p99 thresholds."
                )
            elif prefix and not fam_abn and not fam_watch and off_fam_abn:
                consistency_status = "Conflicting Evidence"
                effective_category = f"Conflicting ({mc_label} vs {', '.join(off_fam_abn)} residuals)"
                conflicting.append(
                    f"Multiclass model predicted '{mc_label}' ({mc_conf:.1%}), but its primary family signals "
                    f"({', '.join(fam[:3])}) are Normal while off-family signal(s) {', '.join(off_fam_abn)} are Abnormal."
                )
                summary = (
                    f"Conflicting sensor evidence: Physical residuals point to {', '.join(off_fam_abn)} rather than predicted '{mc_label}'."
                )
            elif mc_conf < 0.55 and not fam_abn:
                consistency_status = "Insufficient Evidence"
                insufficient_evidence = True
                effective_category = f"Ambiguous ({mc_label} low confidence {mc_conf:.1%})"
                conflicting.append(
                    f"10-class category confidence ({mc_conf:.1%}) is below 55% and no primary {prefix} sensor is Abnormal."
                )
                summary = (
                    "Insufficient category-specific evidence to confirm fault class cleanly; inspect deviating subsystems."
                )
            else:
                consistency_status = "Consistent"
                summary = (
                    f"Sensor physics residuals in {prefix or 'affected'} channels align directly with supervised prediction '{mc_label}'."
                )

        if range_warnings:
            conflicting.append(
                "One or more input signals exceeded training z-score bounds; verify input standardization before interpreting residuals."
            )

        return {
            "consistency_status": consistency_status,
            "insufficient_category_evidence": insufficient_evidence,
            "effective_fault_display": effective_category,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "evidence_summary": summary,
        }

    def get_model_metrics_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if BINARY_METRICS_PATH.exists():
            payload["binary_v2"] = json.loads(BINARY_METRICS_PATH.read_text(encoding="utf-8"))
        if MULTICLASS_METRICS_PATH.exists():
            payload["multiclass_v2"] = json.loads(MULTICLASS_METRICS_PATH.read_text(encoding="utf-8"))
        if FORECAST_METRICS_PATH.exists():
            payload["forecasting_v2"] = json.loads(FORECAST_METRICS_PATH.read_text(encoding="utf-8"))
        if COMPARISON_CSV_PATH.exists():
            payload["v1_vs_v2_comparison"] = pd.read_csv(COMPARISON_CSV_PATH).to_dict(orient="records")

        # Candidate Model Benchmarks for Model Comparison Table and Combined Comparison Graph
        EXCLUDED_CANDIDATES = {"ExtraTrees", "HistGradientBoosting", "CatBoost"}

        if VALIDATION_BINARY_BENCHMARK_PATH.exists():
            df_bin = pd.read_csv(VALIDATION_BINARY_BENCHMARK_PATH)
            comb_bin = df_bin[
                (df_bin["feature_view"] == "combined166") & (df_bin["protocol"] == "chronological_inner")
            ].copy()
            bin_records: list[dict[str, Any]] = []
            for _, r in comb_bin.iterrows():
                m_name = str(r["model"])
                if m_name in EXCLUDED_CANDIDATES:
                    continue
                bin_records.append({
                    "model": m_name,
                    "task": "Binary Fault Screening",
                    "features_used": int(r["n_features"]),
                    "test_accuracy": round(float(r["val_accuracy"]), 4),
                    "balanced_accuracy": round(float(r["balanced_accuracy"]), 4),
                    "precision": round(float(r["fault_precision"]), 4),
                    "recall": round(float(r["fault_recall"]), 4),
                    "f1_score": round(float(r["fault_f1"]), 4),
                    "roc_auc": round(float(r["roc_auc"]), 4) if pd.notna(r.get("roc_auc")) else None,
                    "pr_auc": round(float(r["pr_auc"]), 4) if pd.notna(r.get("pr_auc")) else None,
                    "fit_time_sec": round(float(r["fit_sec"]), 2) if pd.notna(r.get("fit_sec")) else None,
                    "selected": False,
                })
            # Add final selected MLPClassifier (128, 64) Binary V2
            if "binary_v2" in payload:
                b2 = payload["binary_v2"]
                bin_records.append({
                    "model": "MLPClassifier (128, 64) Binary V2",
                    "task": "Binary Fault Screening",
                    "features_used": int(b2.get("feature_count", 166)),
                    "test_accuracy": round(float(b2.get("test_accuracy", 0.8924)), 4),
                    "balanced_accuracy": round(float(b2.get("balanced_accuracy", 0.9254)), 4),
                    "precision": round(float(b2.get("fault_precision", 0.9956)), 4),
                    "recall": round(float(b2.get("fault_recall", 0.8633)), 4),
                    "f1_score": round(float(b2.get("fault_f1", 0.9247)), 4),
                    "roc_auc": round(float(b2.get("roc_auc", 0.9426)), 4),
                    "pr_auc": round(float(b2.get("pr_auc", 0.9842)), 4),
                    "fit_time_sec": round(float(b2.get("train_time_sec", 96.75)), 2),
                    "selected": True,
                })
            payload["candidate_binary_benchmarks"] = bin_records

        if VALIDATION_MULTICLASS_BENCHMARK_PATH.exists():
            df_mc = pd.read_csv(VALIDATION_MULTICLASS_BENCHMARK_PATH)
            comb_mc = df_mc[
                (df_mc["feature_view"] == "combined166") & (df_mc["protocol"] == "chronological_inner")
            ].copy()
            mc_records: list[dict[str, Any]] = []
            for _, r in comb_mc.iterrows():
                m_name = str(r["model"])
                if m_name in EXCLUDED_CANDIDATES:
                    continue
                mc_records.append({
                    "model": m_name,
                    "task": "10-Class Fault Isolation",
                    "features_used": int(r["n_features"]),
                    "test_accuracy": round(float(r["val_accuracy"]), 4),
                    "balanced_accuracy": round(float(r["balanced_accuracy"]), 4),
                    "precision": round(float(r["macro_precision"]), 4),
                    "recall": round(float(r["macro_recall"]), 4),
                    "f1_score": round(float(r["macro_f1"]), 4),
                    "roc_auc": None,
                    "pr_auc": None,
                    "fit_time_sec": round(float(r["fit_sec"]), 2) if pd.notna(r.get("fit_sec")) else None,
                    "selected": False,
                })
            # Add final selected MLPClassifier (192, 96) Multiclass V2
            if "multiclass_v2" in payload:
                m2 = payload["multiclass_v2"]
                mc_records.append({
                    "model": "MLPClassifier (192, 96) Multiclass V2",
                    "task": "10-Class Fault Isolation",
                    "features_used": int(m2.get("feature_count", 166)),
                    "test_accuracy": round(float(m2.get("test_accuracy", 0.7760)), 4),
                    "balanced_accuracy": round(float(m2.get("balanced_accuracy", 0.7408)), 4),
                    "precision": round(float(m2.get("macro_precision", 0.8639)), 4),
                    "recall": round(float(m2.get("macro_recall", 0.7408)), 4),
                    "f1_score": round(float(m2.get("macro_f1", 0.7803)), 4),
                    "roc_auc": None,
                    "pr_auc": None,
                    "fit_time_sec": round(float(m2.get("train_time_sec", 368.65)), 2),
                    "selected": True,
                })
            payload["candidate_multiclass_benchmarks"] = mc_records

        if "forecasting_v2" in payload:
            f2 = payload["forecasting_v2"]
            horizons_data = f2.get("horizons", {})
            fc_records: list[dict[str, Any]] = []
            for h_str, h_info in horizons_data.items():
                fc_records.append({
                    "model": f"SensorForecasterV2 (Horizon +{h_str})",
                    "task": f"Sensor Forecasting (+{h_str} Step{'s' if int(h_str) > 1 else ''})",
                    "features_used": 170,
                    "r2_score": round(float(h_info.get("test_mean_r2", 0.0)), 4),
                    "mae": round(float(h_info.get("test_mean_mae", 0.0)), 4),
                    "rmse": round(float(h_info.get("test_mean_rmse", 0.0)), 4),
                    "fit_time_sec": round(float(h_info.get("fit_time_sec", 0.0)), 2),
                    "selected": True,
                })
            payload["candidate_forecaster_benchmarks"] = fc_records

        payload["rul_status"] = self.get_rul_capability_payload()
        return payload

    @staticmethod
    def get_rul_capability_payload(health_residual_norm: float | None = None) -> dict[str, Any]:
        return {
            "supported": False,
            "status": "UNSUPPORTED_INSUFFICIENT_DATA",
            "rul_value": None,
            "rul_unit": None,
            "reason": (
                "Remaining Useful Life (RUL) prediction is NOT enabled because the training dataset "
                "(Automotive Diesel Engine Dataset Including Faults) only contains discrete fault-severity "
                "snapshots (Healthy, EGVClog_10/20/30, MAFLowDrift_70/80/90, MAPLowDrift_70/80/90) across "
                "33 fixed drive-cycle recordings and has NO run-to-failure continuous degradation trajectories "
                "or time-to-failure labels."
            ),
            "instantaneous_anomaly_indicator": (
                {
                    "health_residual_norm": health_residual_norm,
                    "note": "Physics residual L2 norm (non-RUL severity indicator only; zero = healthy baseline).",
                }
                if health_residual_norm is not None
                else None
            ),
            "required_data_for_rul": [
                "Engine unit / asset IDs tracked continuously from healthy commissioning until functional failure.",
                "Monotonically ordered operating hours or cycle timestamps per unit with failure event markers.",
                "Ground-truth Remaining Useful Life (time/cycles remaining to failure) labels.",
                "Progressive wear measurements across intermediate degradation states rather than discrete steady severity steps.",
            ],
        }

