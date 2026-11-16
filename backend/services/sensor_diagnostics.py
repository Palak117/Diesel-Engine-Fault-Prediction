"""Sensor-Level Predictive Maintenance Engine for AutoGuard AI V2.

Uses the frozen Healthy-only PhysicsResidualTransformer baselines, train-split
residual quantiles (p95/p99), and overall ML engine diagnosis to isolate
individual abnormal sensors without fabricating failures or diagnoses.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from preprocessing.physics_residuals_v2 import BASE_SIGNALS, OP_CORE_COLS, TARGET_SIGNALS


# Grounded strictly in train-split Healthy residual fit quality & quantiles
# measured against frozen PhysicsResidualTransformer (never using test data).
SENSOR_SPECS: dict[str, dict[str, Any]] = {
    "TempEGR": {
        "tier": "reliable_primary",
        "xs_r2": 0.994,
        "op_r2": 0.755,
        "xs_p95": 2.16,
        "xs_p99": 3.58,
        "op_p99": 2.68,
        "fault_families": ("EGVClog",),
        "description": "EGR gas temperature upstream of EGR cooler",
        "possible_causes": [
            "EGR passage or valve flow restriction reducing exhaust gas flow through the EGR loop.",
            "EGR gas temperature sensor calibration drift or thermal fouling.",
            "Upstream exhaust thermal shift altering EGR loop enthalpy.",
        ],
        "inspection_steps": [
            "Compare TempEGR against TempCoEGR and ExTemp using diagnostic scan telemetry.",
            "Inspect EGR valve pintle and upstream EGR pipework for soot accumulation.",
            "Verify TempEGR thermistor resistance/wiring integrity at ambient temperature.",
        ],
        "corrective_actions": [
            "Perform EGR valve and passage decarbonization if physical restriction is confirmed.",
            "Replace TempEGR sensor only if bench resistance/harness checks fail.",
        ],
    },
    "HPCInPrs": {
        "tier": "reliable_primary",
        "xs_r2": 0.994,
        "op_r2": 0.789,
        "xs_p95": 1.68,
        "xs_p99": 3.84,
        "op_p99": 3.45,
        "fault_families": ("MAFLowDrift", "MAPLowDrift"),
        "description": "High-pressure compressor inlet pressure",
        "possible_causes": [
            "Secondary airflow/pressure balance shift induced by upstream MAF or downstream MAP drift.",
            "Pre-compressor intake restriction (clogged air filter or collapsed intake duct).",
            "HPCInPrs pressure transducer offset or wiring fault.",
        ],
        "inspection_steps": [
            "Check primary MAF and MAP diagnoses first if either fault is active.",
            "Inspect air filter differential pressure and pre-turbo intake hose.",
            "Verify HPCInPrs key-on engine-off barometric reading.",
        ],
        "corrective_actions": [
            "Resolve confirmed upstream air-filter restriction, intake leak, or primary MAF/MAP drift.",
            "Replace HPCInPrs transducer only if static barometric calibration check fails.",
        ],
    },
    "MAP": {
        "tier": "reliable_primary",
        "xs_r2": 0.993,
        "op_r2": 0.826,
        "xs_p95": 1.79,
        "xs_p99": 3.54,
        "op_p99": 3.55,
        "fault_families": ("MAPLowDrift",),
        "description": "Intake Manifold Absolute Pressure",
        "possible_causes": [
            "MAP sensor low-drift / calibration offset or soot-fouled manifold pressure port.",
            "Charge-air piping, intercooler (CAC), or intake manifold boost leak.",
            "Turbocharger/VGT boost control under-delivery.",
        ],
        "inspection_steps": [
            "Verify MAP sensor key-on engine-off reading against ambient barometric pressure.",
            "Inspect MAP sensor port and connector harness for oil/soot blockage or corrosion.",
            "Pressure-test charge-air cooler and boost hoses for leaks if physical boost is low.",
        ],
        "corrective_actions": [
            "Clean pressure port or repair verified boost leaks before replacing hardware.",
            "Replace MAP sensor if bench/KOEO plausibility check confirms sensor drift.",
        ],
    },
    "ExTemp": {
        "tier": "reliable_primary",
        "xs_r2": 0.991,
        "op_r2": 0.795,
        "xs_p95": 2.14,
        "xs_p99": 3.67,
        "op_p99": 2.62,
        "fault_families": ("EGVClog", "MAFLowDrift"),
        "description": "Exhaust Gas Temperature (EGT)",
        "possible_causes": [
            "Altered air-fuel combustion ratio caused by MAF drift or EGR restriction.",
            "Exhaust temperature probe calibration drift or exhaust manifold leak.",
        ],
        "inspection_steps": [
            "Cross-check ExTemp against LPTOutTemp and TempEGR at steady load.",
            "Inspect EGT thermocouple harness and probe seating.",
        ],
        "corrective_actions": [
            "Address upstream MAF/EGR combustion imbalance first if diagnosed.",
            "Replace EGT probe only if independent thermocouple plausibility test fails.",
        ],
    },
    "PrsEGR": {
        "tier": "reliable_primary",
        "xs_r2": 0.965,
        "op_r2": 0.850,
        "xs_p95": 2.00,
        "xs_p99": 3.81,
        "op_p99": 3.35,
        "fault_families": ("EGVClog", "MAPLowDrift"),
        "description": "EGR / Exhaust manifold pressure (alias ExPrs)",
        "possible_causes": [
            "EGR flow restriction or back-pressure shift across the EGR/turbine junction.",
            "Secondary pressure imbalance associated with MAP/boost deviation.",
            "EGR/exhaust pressure sensor blockage or drift.",
        ],
        "inspection_steps": [
            "Compare PrsEGR against MAP and HPCInPrs across steady operating points.",
            "Inspect EGR/exhaust pressure tap tube for soot clogging or condensation damage.",
        ],
        "corrective_actions": [
            "Clear blocked pressure sensing line or service restricted EGR assembly if confirmed.",
            "Replace PrsEGR sensor only after physical pressure tap verification.",
        ],
    },
    "MAF": {
        "tier": "reliable_primary",
        "xs_r2": 0.953,
        "op_r2": 0.752,
        "xs_p95": 2.07,
        "xs_p99": 3.75,
        "op_p99": 3.79,
        "fault_families": ("MAFLowDrift",),
        "description": "Mass Air Flow sensor",
        "possible_causes": [
            "MAF hot-film sensor contamination (oil/dust) or electrical low-drift.",
            "Unmetered air leak in pre-turbo intake ducting bypassing the MAF element.",
            "Intake air filter restriction altering flow profile.",
        ],
        "inspection_steps": [
            "Inspect MAF hot-film element and electrical connector for contamination or corrosion.",
            "Smoke-test pre-turbo intake ducting between MAF housing and compressor inlet.",
            "Compare measured MAF against speed-density airflow implied by EngRPM and MAP.",
        ],
        "corrective_actions": [
            "Repair intake air leaks or clean contaminated MAF element with approved MAF cleaner.",
            "Replace MAF sensor and reset ECU air-adaptation values if drift persists.",
        ],
    },
    "InTemp": {
        "tier": "reliable_primary",
        "xs_r2": 0.948,
        "op_r2": 0.659,
        "xs_p95": 2.10,
        "xs_p99": 3.55,
        "op_p99": 3.21,
        "fault_families": ("EGVClog", "MAPLowDrift"),
        "description": "Intake manifold air temperature",
        "possible_causes": [
            "Altered EGR-to-fresh-air mixing thermal ratio due to EGR restriction or boost shift.",
            "Charge-air cooler heat rejection variance or InTemp thermistor drift.",
        ],
        "inspection_steps": [
            "Compare InTemp against CACOutTemp and TempCoEGR during steady load.",
            "Inspect intake manifold air-temp thermistor and connector.",
        ],
        "corrective_actions": [
            "Resolve confirmed upstream EGR or charge-air thermal imbalance.",
            "Replace intake temperature sensor only if cold-soak ambient comparison fails.",
        ],
    },
    "HPCOutTemp": {
        "tier": "reliable_primary",
        "xs_r2": 0.945,
        "op_r2": 0.684,
        "xs_p95": 2.11,
        "xs_p99": 3.47,
        "op_p99": 3.15,
        "fault_families": ("MAPLowDrift", "EGVClog"),
        "description": "High-pressure compressor outlet temperature",
        "possible_causes": [
            "Compressor pressure-ratio shift associated with boost/MAP or EGR flow anomaly.",
            "Compressor fouling or temperature probe offset.",
        ],
        "inspection_steps": [
            "Compare HPCOutTemp against CACOutTemp and MAP/HPCInPrs pressure ratio.",
            "Inspect charge-air outlet temperature probe harness.",
        ],
        "corrective_actions": [
            "Resolve primary boost/MAP or EGR fault before servicing turbocharger hardware.",
            "Replace sensor only if cold-soak comparison confirms offset.",
        ],
    },
    "O2concEx": {
        "tier": "reliable_primary",
        "xs_r2": 0.942,
        "op_r2": 0.904,
        "xs_p95": 1.92,
        "xs_p99": 3.11,
        "op_p99": 3.01,
        "fault_families": ("MAFLowDrift", "MAPLowDrift"),
        "description": "Exhaust O2 concentration",
        "possible_causes": [
            "Air-fuel ratio shift caused by upstream MAF drift, MAP/boost loss, or EGR imbalance.",
            "Wideband exhaust O2 / lambda sensor poisoning or calibration offset.",
        ],
        "inspection_steps": [
            "Check primary MAF and MAP diagnoses before servicing the exhaust O2 sensor.",
            "Inspect O2 sensor heater circuit, connector, and exhaust leak upstream of probe.",
        ],
        "corrective_actions": [
            "Correct primary airflow (MAF/MAP) or exhaust-leak issues first.",
            "Replace O2 sensor only if free-air reference calibration fails.",
        ],
    },
    "TempCoEGR": {
        "tier": "reliable_primary",
        "xs_r2": 0.900,
        "op_r2": 0.542,
        "xs_p95": 1.80,
        "xs_p99": 4.55,
        "op_p99": 4.32,
        "fault_families": ("EGVClog",),
        "description": "Cooled EGR outlet temperature",
        "possible_causes": [
            "EGR cooler fouling/clogging or upstream EGR valve flow restriction.",
            "Coolant flow deficiency through EGR cooler or TempCoEGR thermistor drift.",
        ],
        "inspection_steps": [
            "Evaluate temperature delta between TempEGR and TempCoEGR.",
            "Inspect EGR cooler for soot blockage and verify coolant circulation.",
        ],
        "corrective_actions": [
            "Clean or replace restricted EGR cooler/valve assembly if physical blockage is verified.",
            "Verify TempCoEGR thermistor at ambient temperature before sensor replacement.",
        ],
    },
    "LPTOutTemp": {
        "tier": "contextual_secondary",
        "xs_r2": 0.875,
        "op_r2": 0.576,
        "xs_p95": 1.99,
        "xs_p99": 2.76,
        "op_p99": 2.41,
        "fault_families": ("MAPLowDrift", "EGVClog"),
        "description": "Low-pressure turbine outlet temperature (thermal inertia; moderate baseline R2=0.875)",
        "possible_causes": [
            "Transient exhaust thermal lag or secondary shift from ExTemp/boost changes.",
            "Downstream exhaust temperature probe offset.",
        ],
        "inspection_steps": [
            "Confirm LPTOutTemp deviation persists at steady engine load (>10 steps) to rule out thermal lag.",
            "Compare with ExTemp and inspect downstream exhaust probe wiring.",
        ],
        "corrective_actions": [
            "Treat transient deviations as secondary thermal context unless sustained at steady load.",
        ],
    },
    "CACOutTemp": {
        "tier": "contextual_secondary",
        "xs_r2": 0.801,
        "op_r2": 0.561,
        "xs_p95": 1.69,
        "xs_p99": 4.60,
        "op_p99": 5.30,
        "fault_families": ("MAPLowDrift",),
        "description": "Charge air cooler outlet temperature (moderate baseline R2=0.801)",
        "possible_causes": [
            "Intercooler airflow/coolant thermal transient or ambient temperature difference.",
            "CAC fouling or CACOutTemp thermistor offset (only if sustained above p99).",
        ],
        "inspection_steps": [
            "Check CAC fin cleanliness and charge-air pressure drop at steady load.",
            "Verify CACOutTemp against InTemp and ambient conditions.",
        ],
        "corrective_actions": [
            "Inspect intercooler core and hose connections before replacing temperature sensor.",
        ],
    },
    "EGR_position_desired": {
        "tier": "contextual_secondary",
        "xs_r2": 0.784,
        "op_r2": 0.481,
        "xs_p95": 2.38,
        "xs_p99": 3.87,
        "op_p99": 3.50,
        "fault_families": ("EGVClog",),
        "description": "Commanded EGR valve position setpoint (ECU control output in [0, 75])",
        "possible_causes": [
            "ECU closed-loop compensation opening EGR command wider due to suspected EGR valve clogging.",
            "Secondary ECU airflow-control reaction to MAF or MAP drift (not a standalone sensor fault).",
        ],
        "inspection_steps": [
            "Check EGR valve actual mechanical travel against commanded EGR_position_desired.",
            "Inspect EGR valve/cooler for carbon restriction if paired with EGVClog diagnosis.",
        ],
        "corrective_actions": [
            "Do NOT replace as a sensor failure; inspect EGR actuator/valve flow path instead.",
        ],
    },
    "InThrPos": {
        "tier": "contextual_secondary",
        "xs_r2": 0.761,
        "op_r2": 0.476,
        "xs_p95": 1.97,
        "xs_p99": 2.85,
        "op_p99": 2.67,
        "fault_families": ("MAFLowDrift", "MAPLowDrift"),
        "description": "Intake throttle position (ECU air-path actuator/control response; R2=0.761)",
        "possible_causes": [
            "ECU throttle modulation reacting to boost (MAP) or airflow (MAF) drift.",
            "Throttle body carbon sticking or actuator tracking offset (if primary MAF/MAP are normal).",
        ],
        "inspection_steps": [
            "Check primary MAP/MAF sensor readings first; InThrPos commonly shifts passively during boost/MAF faults.",
            "Command throttle sweep test and inspect throttle plate for deposits.",
        ],
        "corrective_actions": [
            "Resolve confirmed MAF/MAP faults before servicing intake throttle hardware.",
        ],
    },
    "NOxconcEx": {
        "tier": "contextual_secondary",
        "xs_r2": 0.759,
        "op_r2": 0.604,
        "xs_p95": 1.88,
        "xs_p99": 4.24,
        "op_p99": 4.03,
        "fault_families": ("EGVClog",),
        "description": "Exhaust NOx concentration (combustion-sensitive; moderate baseline R2=0.759)",
        "possible_causes": [
            "Elevated combustion NOx caused by reduced EGR gas recirculation (EGVClog).",
            "High-load combustion transient or exhaust NOx sensor drift.",
        ],
        "inspection_steps": [
            "Inspect EGR loop (TempEGR, PrsEGR) if elevated NOx aligns with EGVClog.",
            "Confirm NOx reading over steady-state >10 steps before suspecting NOx probe drift.",
        ],
        "corrective_actions": [
            "Service verified EGR flow restriction first; test NOx probe plausibility if EGR is clear.",
        ],
    },
    "EngRPM": {
        "tier": "operating_reference",
        "description": "Engine rotational speed (operating-point input; no independent fault baseline)",
    },
    "EngTq": {
        "tier": "operating_reference",
        "description": "Engine load torque (operating-point input; no independent fault baseline)",
    },
}

UNSUPPORTED_SENSOR_DESCRIPTIONS = {
    "CHT": "Cylinder Head Temperature — not present in training dataset.",
    "FuelFlow": "Fuel Flow Rate — not present in training dataset.",
    "OilTemp": "Oil Temperature — not present in training dataset.",
    "OilPrs": "Oil Pressure — not present in training dataset.",
    "Vibration": "Engine Vibration / Accelerometer — not present in training dataset.",
    "BatteryVoltage": "Battery Voltage — not present in training dataset.",
    "AlternatorCurrent": "Alternator Current — not present in training dataset.",
}


PRIMARY_DRIVER_MAP: dict[str, tuple[str, ...]] = {
    "MAFLowDrift": ("MAF",),
    "MAPLowDrift": ("MAP",),
    "EGVClog": ("TempEGR", "TempCoEGR", "PrsEGR"),
}


def build_sensor_capability_catalog() -> dict[str, Any]:
    """Return scientifically grounded per-sensor diagnosability capability report."""
    reliable = []
    contextual = []
    operating_ref = []
    for sig in BASE_SIGNALS:
        sp = SENSOR_SPECS[sig]
        item = {"sensor": sig, "tier": sp["tier"], "description": sp["description"]}
        if sp["tier"] == "reliable_primary":
            item.update({
                "healthy_xs_r2": sp["xs_r2"],
                "healthy_op_r2": sp["op_r2"],
                "healthy_xs_p95_z": sp["xs_p95"],
                "healthy_xs_p99_z": sp["xs_p99"],
            })
            reliable.append(item)
        elif sp["tier"] == "contextual_secondary":
            item.update({
                "healthy_xs_r2": sp["xs_r2"],
                "healthy_op_r2": sp["op_r2"],
                "healthy_xs_p95_z": sp["xs_p95"],
                "healthy_xs_p99_z": sp["xs_p99"],
                "limitation": "Moderate Healthy baseline R2 (<0.90) or ECU control setpoint; only flagged at >= p99/3.5z with contextual qualification.",
            })
            contextual.append(item)
        else:
            item["limitation"] = "Operating-point driver input (OP_CORE_COLS); defines engine regime rather than having a failure label or residual baseline."
            operating_ref.append(item)

    return {
        "reliable_primary_sensors": reliable,
        "contextual_secondary_sensors": contextual,
        "operating_reference_inputs": operating_ref,
        "optional_alias_signals": {"ExPrs": "100% identical to PrsEGR in dataset; uses PrsEGR baseline if mapped."},
        "unsupported_sensors": [
            {"sensor": k, "reason": v} for k, v in UNSUPPORTED_SENSOR_DESCRIPTIONS.items()
        ],
    }


def compute_baselines_for_latest_row(rt: Any, df_seq: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Compute exact Healthy expected xs & op baselines for the latest step in df_seq."""
    from preprocessing.feature_engineering_v2 import compute_causal_features

    work = df_seq.copy().reset_index(drop=True)
    if not all(f"{c}_diff" in work.columns for c in BASE_SIGNALS):
        work = compute_causal_features(work, group_cols=None)

    op_mat = rt._build_op_matrix(work.iloc[[-1]], suffix="")
    op_scaled = rt.op_scaler_.transform(op_mat)
    base_latest = work[BASE_SIGNALS].iloc[-1].to_numpy(dtype=np.float64)
    col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}

    baselines: dict[str, dict[str, float]] = {}
    for col in TARGET_SIGNALS:
        actual = float(work[col].iloc[-1])
        op_exp = float(rt.op_models_[col].predict(op_scaled)[0])
        op_std = float(rt.op_res_std_[col])
        op_z = float((actual - op_exp) / op_std)

        pred_idx = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
        xs_in = rt.xs_scalers_[col].transform(base_latest[pred_idx].reshape(1, -1))
        xs_exp = float(rt.xs_models_[col].predict(xs_in)[0])
        xs_std = float(rt.xs_res_std_[col])
        xs_z = float((actual - xs_exp) / xs_std)

        baselines[col] = {
            "actual": actual,
            "xs_expected": xs_exp,
            "xs_std": xs_std,
            "xs_res_z": xs_z,
            "op_expected": op_exp,
            "op_std": op_std,
            "op_res_z": op_z,
        }
    return baselines


def _compute_sensor_priority(
    abs_z: float,
    p99: float,
    tier: str,
    role_in_diagnosis: str,
    condition: str,
    predicted_fault: str,
    range_warnings: list[str],
) -> str:
    if range_warnings:
        # Guard against unscaled / physical-unit inputs causing false Critical alerts
        return "High" if abs_z >= max(5.0, p99) else "Medium"

    if role_in_diagnosis == "coupled_downstream_effect":
        return "Medium" if abs_z >= max(5.0, p99 * 1.5) else "Low"

    if tier == "contextual_secondary":
        # Actuators / thermal-lag / moderate-R2 channels stay <= High unless primary EGV clog 10 is confirmed
        if predicted_fault == "EGVClog_10" and role_in_diagnosis == "primary_fault_driver" and abs_z >= p99:
            return "High"
        return "Medium"

    # reliable_primary sensor
    if role_in_diagnosis == "primary_fault_driver":
        if predicted_fault.endswith("_70") or predicted_fault.endswith("_10") or abs_z >= max(6.0, p99 * 2.0):
            return "Critical"
        if predicted_fault.endswith("_80") or predicted_fault.endswith("_20") or abs_z >= max(4.0, p99 * 1.2):
            return "High"
        return "Medium"

    if condition == "Healthy":
        return "Medium" if abs_z >= max(4.5, p99 * 1.2) else "Low"
    return "High" if abs_z >= max(5.0, p99 * 1.5) else "Medium"


def build_sensor_level_diagnostics(
    rt: Any,
    df_seq: pd.DataFrame,
    condition: str,
    fault_probability: float,
    predicted_fault_category: str,
    multiclass_confidence: float,
    train_bounds: dict[str, tuple[float, float]],
    range_warnings: list[str],
    exprs_provided: bool = False,
    exprs_value: float | None = None,
    unsupported_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build complete Sensor-Level Predictive Maintenance diagnostics for all 17 signals."""
    baselines = compute_baselines_for_latest_row(rt, df_seq)
    latest_row = df_seq.iloc[-1]
    engine_fault_prefix = next(
        (p for p in ("EGVClog", "MAFLowDrift", "MAPLowDrift") if predicted_fault_category.startswith(p)),
        None,
    )

    abnormal_sensors: list[dict[str, Any]] = []
    normal_sensors: list[str] = []
    elevated_unconfirmed_sensors: list[dict[str, Any]] = []
    operating_inputs_status: list[dict[str, Any]] = []
    sensor_status_map: dict[str, dict[str, Any]] = {}

    for col in OP_CORE_COLS:
        val = round(float(latest_row[col]), 4)
        lo, hi = train_bounds.get(col, (None, None))
        in_range = True if (lo is None or hi is None) else (lo <= val <= hi)
        spec = SENSOR_SPECS[col]
        op_item = {
            "sensor_name": col,
            "actual_reading": val,
            "tier": "operating_reference",
            "status": "In Range (Operating Point Reference)" if in_range else "Out of Training Range (Check Units/Scaling)",
            "training_bounds": [round(lo, 4), round(hi, 4)] if lo is not None else None,
            "limitation": "Operating-point input (EngRPM/EngTq); no independent sensor failure baseline exists in dataset.",
        }
        operating_inputs_status.append(op_item)
        sensor_status_map[col] = {
            "sensor_name": col,
            "status": "Normal" if in_range else "Watch",
            "diagnosability_tier": "operating_reference",
            "role_in_diagnosis": "operating_reference_driver",
            "actual_reading": val,
            "expected_healthy_baseline": None,
            "measured_deviation": None,
            "explanation": (
                f"{col} = {val} is within training range [{lo:.3f}, {hi:.3f}]. "
                "Operating-point reference driver used to condition expected Healthy baselines for the 15 target sensors; no independent sensor fault label exists."
                if in_range
                else f"{col} = {val} falls outside Healthy training bounds [{lo:.3f}, {hi:.3f}]. Verify z-score standardization rather than treating as mechanical failure."
            ),
            "possible_causes": [] if in_range else ["Input supplied in unscaled physical units (RPM/Nm) rather than training z-score units."],
            "recommended_inspection": ["Verify input scaling matches Healthy z-score training bounds."] if not in_range else ["No fault action needed; operating point driver."],
            "suggested_actions": [] if in_range else ["Convert input to Healthy-standardized z-score before interpreting residuals."],
            "maintenance_priority": "Low" if in_range else "Medium",
        }

    primary_targets = PRIMARY_DRIVER_MAP.get(engine_fault_prefix, ())

    # 1. First pass: identify candidate primary abnormal signals based on operating-point deviation or explicit ML fault target
    # Operating point residuals condition solely on EngRPM and EngTq, guaranteeing immunity to peer cross-talk.
    primary_candidates: list[str] = []
    for col in TARGET_SIGNALS:
        spec = SENSOR_SPECS[col]
        b = baselines[col]
        op_z = b["op_res_z"]
        xs_z = b["xs_res_z"]
        xs_p95 = float(spec.get("xs_p95", 2.0))
        xs_p99 = float(spec.get("xs_p99", 3.5))
        op_p99 = float(spec.get("op_p99", 3.5))

        is_primary_target = (condition == "Faulty" and col in primary_targets)

        if condition == "Healthy":
            is_candidate = (abs(xs_z) >= max(xs_p99, 4.0) and abs(op_z) >= max(op_p99, 2.5))
        else:
            is_candidate = (
                (abs(op_z) >= op_p99 and abs(xs_z) >= xs_p95)
                or (abs(xs_z) >= xs_p99 and abs(op_z) >= 2.5)
                or (is_primary_target and abs(xs_z) >= xs_p95 and abs(op_z) >= 1.5)
            )
        if is_candidate:
            primary_candidates.append(col)

    # 2. Second pass: build clean operating-point baseline vector to decouple peer cross-sensor propagation
    clean_row = latest_row[BASE_SIGNALS].copy()
    for col in primary_candidates:
        clean_row[col] = baselines[col]["op_expected"]

    col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
    decoupled_residuals: dict[str, dict[str, float]] = {}
    for col in TARGET_SIGNALS:
        pred_idx = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
        clean_sub = clean_row.iloc[pred_idx].to_numpy(dtype=np.float64).reshape(1, -1)
        xs_in = rt.xs_scalers_[col].transform(clean_sub)
        xs_exp_dec = float(rt.xs_models_[col].predict(xs_in)[0])
        xs_std = float(rt.xs_res_std_[col])
        xs_z_dec = float((baselines[col]["actual"] - xs_exp_dec) / xs_std)
        decoupled_residuals[col] = {
            "xs_z_raw": baselines[col]["xs_res_z"],
            "xs_z_decoupled": xs_z_dec,
            "xs_exp_decoupled": xs_exp_dec,
            "op_z": baselines[col]["op_res_z"],
        }

    # 3. Third pass: categorize target signals into Primary Abnormal, Secondary Correlated, Watch, Normal
    secondary_correlated_sensors: list[dict[str, Any]] = []

    for col in TARGET_SIGNALS:
        spec = SENSOR_SPECS[col]
        b = baselines[col]
        d = decoupled_residuals[col]
        xs_z = b["xs_res_z"]
        dec_xs_z = d["xs_z_decoupled"]
        op_z = b["op_res_z"]
        abs_xs_z = abs(xs_z)
        abs_dec_z = abs(dec_xs_z)
        tier = spec["tier"]
        p95 = float(spec["xs_p95"])
        p99 = float(spec["xs_p99"])
        op_p99 = float(spec.get("op_p99", 3.5))
        raw_dev = b["actual"] - b["xs_expected"]
        dec_dev = b["actual"] - d["xs_exp_decoupled"]

        baseline_obj = {
            "cross_sensor_expected": round(b["xs_expected"], 4),
            "cross_sensor_std": round(b["xs_std"], 4),
            "cross_sensor_healthy_r2": spec["xs_r2"],
            "decoupled_cross_sensor_expected": round(d["xs_exp_decoupled"], 4),
            "operating_point_expected": round(b["op_expected"], 4),
            "operating_point_std": round(b["op_std"], 4),
            "operating_point_healthy_r2": spec["op_r2"],
        }
        deviation_obj = {
            "raw_delta_vs_xs_expected": round(raw_dev, 4),
            "cross_sensor_residual_z": round(xs_z, 3),
            "decoupled_cross_sensor_residual_z": round(dec_xs_z, 3),
            "operating_point_residual_z": round(op_z, 3),
            "healthy_threshold_p95_z": p95,
            "healthy_threshold_p99_z": p99,
        }

        # Case A: Candidate primary fault driver
        if col in primary_candidates:
            role = "primary_fault_driver"
            priority = _compute_sensor_priority(
                abs_z=abs_xs_z,
                p99=p99,
                tier=tier,
                role_in_diagnosis=role,
                condition=condition,
                predicted_fault=predicted_fault_category,
                range_warnings=range_warnings,
            )
            direction = "above" if xs_z > 0 else "below"
            expl = (
                f"{col} reading ({b['actual']:.4f}) is {abs(raw_dev):.4f} units ({xs_z:+.2f} sigma) {direction} "
                f"the Healthy cross-sensor baseline ({b['xs_expected']:.4f} ± {b['xs_std']:.4f}), "
                f"with confirmed operating-point deviation ({op_z:+.2f} sigma). Primary fault driver."
            )
            if engine_fault_prefix and engine_fault_prefix in spec.get("fault_families", ()):
                expl += f" Consistent with overall engine diagnosis ({predicted_fault_category}, p_fault={fault_probability:.1%})."
            if range_warnings:
                expl += " Caution: out-of-range inputs detected — verify standardized z-score scaling first."

            abn_entry = {
                "sensor_name": col,
                "status": "Abnormal",
                "diagnosability_tier": tier,
                "role_in_diagnosis": role,
                "actual_reading": round(b["actual"], 4),
                "expected_healthy_baseline": baseline_obj,
                "measured_deviation": deviation_obj,
                "abnormality_status": "Abnormal (Primary Fault Driver)" if not range_warnings else "Abnormal (Out-of-Range Input Caution)",
                "explanation": expl,
                "possible_causes": list(spec["possible_causes"]),
                "recommended_inspection": list(spec["inspection_steps"]),
                "suggested_actions": list(spec["corrective_actions"]),
                "maintenance_priority": priority,
                "aligned_with_engine_diagnosis": (
                    engine_fault_prefix in spec.get("fault_families", ()) if engine_fault_prefix else True
                ),
            }
            abnormal_sensors.append(abn_entry)
            sensor_status_map[col] = abn_entry
            continue

        # Case B: Secondary correlated deviation (raw xs residual elevated, but decoupled residual and operating point are within bounds)
        if primary_candidates and abs_xs_z >= p95 and abs_dec_z < p99 and abs(op_z) < op_p99:
            role = "secondary_correlated_deviation"
            expl = (
                f"{col} reading ({b['actual']:.4f}) is consistent with expected Healthy operating point for current engine load "
                f"(op_z={op_z:+.2f}). Elevated raw cross-sensor residual ({xs_z:+.2f}z) is a mathematical coupled artifact "
                f"caused by primary fault driver(s) ({', '.join(primary_candidates)}). "
                f"When peer deviation is decoupled, residual resolves to {dec_xs_z:+.2f}z (within normal tolerance). Do not replace this sensor."
            )
            sec_entry = {
                "sensor_name": col,
                "status": "Secondary Correlated Deviation",
                "diagnosability_tier": tier,
                "role_in_diagnosis": role,
                "actual_reading": round(b["actual"], 4),
                "expected_healthy_baseline": baseline_obj,
                "measured_deviation": deviation_obj,
                "abnormality_status": "Coupled Peer Deviation (Hardware Normal)",
                "explanation": expl,
                "possible_causes": [f"Cross-sensor regression coupling responding to abnormal deviation in {', '.join(primary_candidates)}."],
                "recommended_inspection": [
                    f"First investigate primary fault driver ({', '.join(primary_candidates)}) before testing {col} hardware.",
                    *spec["inspection_steps"][:1],
                ],
                "suggested_actions": [
                    f"Do NOT replace {col} solely from this coupled shift; re-evaluate {col} after resolving {', '.join(primary_candidates)}.",
                ],
                "maintenance_priority": "Low",
                "aligned_with_engine_diagnosis": False,
                "attributed_to": list(primary_candidates),
            }
            secondary_correlated_sensors.append(sec_entry)
            sensor_status_map[col] = sec_entry
            continue

        # Case C: Confirmed independent abnormality (still abnormal after peer decoupling)
        if abs_dec_z >= p99 and abs(op_z) >= op_p99:
            role = "independent_sensor_anomaly"
            priority = _compute_sensor_priority(
                abs_z=abs_dec_z,
                p99=p99,
                tier=tier,
                role_in_diagnosis=role,
                condition=condition,
                predicted_fault=predicted_fault_category,
                range_warnings=range_warnings,
            )
            expl = (
                f"{col} reading ({b['actual']:.4f}) shows confirmed independent abnormality "
                f"({dec_xs_z:+.2f} sigma decoupled, op_z={op_z:+.2f}) exceeding Healthy p99 thresholds. "
                "Independent sensor hardware inspection recommended."
            )
            abn_entry = {
                "sensor_name": col,
                "status": "Abnormal",
                "diagnosability_tier": tier,
                "role_in_diagnosis": role,
                "actual_reading": round(b["actual"], 4),
                "expected_healthy_baseline": baseline_obj,
                "measured_deviation": deviation_obj,
                "abnormality_status": "Abnormal (Independent Anomaly)",
                "explanation": expl,
                "possible_causes": list(spec["possible_causes"]),
                "recommended_inspection": list(spec["inspection_steps"]),
                "suggested_actions": list(spec["corrective_actions"]),
                "maintenance_priority": priority,
                "aligned_with_engine_diagnosis": False,
            }
            abnormal_sensors.append(abn_entry)
            sensor_status_map[col] = abn_entry
            continue

        # Case D: Watch (moderate unconfirmed deviation)
        if abs_dec_z >= p95 or abs(op_z) >= 2.0:
            note = (
                f"Elevated above Healthy p95 ({p95:.2f}z) at decoupled residual {dec_xs_z:+.2f}z (op_z={op_z:+.2f}z), "
                f"but below confirmed abnormality threshold (p99={p99:.2f}z); monitor if persistent across subsequent steps."
            )
            elevated_unconfirmed_sensors.append({
                "sensor_name": col,
                "actual_reading": round(b["actual"], 4),
                "xs_residual_z": round(xs_z, 3),
                "decoupled_xs_residual_z": round(dec_xs_z, 3),
                "operating_residual_z": round(op_z, 3),
                "healthy_p95_z": p95,
                "healthy_p99_z": p99,
                "tier": tier,
                "note": note,
            })
            sensor_status_map[col] = {
                "sensor_name": col,
                "status": "Watch",
                "diagnosability_tier": tier,
                "role_in_diagnosis": "watch_elevation",
                "actual_reading": round(b["actual"], 4),
                "expected_healthy_baseline": baseline_obj,
                "measured_deviation": deviation_obj,
                "explanation": note,
                "possible_causes": list(spec["possible_causes"][:1]),
                "recommended_inspection": [spec["inspection_steps"][0]],
                "suggested_actions": ["Monitor across subsequent steps; escalate only if exceedance persists above p99."],
                "maintenance_priority": "Low",
            }
            continue

        # Case E: Normal
        normal_sensors.append(col)
        sensor_status_map[col] = {
            "sensor_name": col,
            "status": "Normal",
            "diagnosability_tier": tier,
            "role_in_diagnosis": "within_tolerance",
            "actual_reading": round(b["actual"], 4),
            "expected_healthy_baseline": baseline_obj,
            "measured_deviation": deviation_obj,
            "explanation": (
                f"{col} reading ({b['actual']:.4f}) is within Healthy baseline tolerance "
                f"({dec_xs_z:+.2f}z vs p95={p95:.2f}z, p99={p99:.2f}z; op_z={op_z:+.2f}z)."
            ),
            "possible_causes": [],
            "recommended_inspection": [],
            "suggested_actions": ["No corrective action required."],
            "maintenance_priority": "Low",
        }

    # Rank abnormal sensors by severity priority then |xs_res_z|
    prio_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    abnormal_sensors.sort(
        key=lambda x: (prio_rank.get(x["maintenance_priority"], 9), -abs(x["measured_deviation"]["cross_sensor_residual_z"]))
    )
    secondary_correlated_sensors.sort(
        key=lambda x: -abs(x["measured_deviation"]["cross_sensor_residual_z"])
    )

    # Optional & Unsupported channel statuses ("Not Provided" when omitted)
    optional_alias_status = {
        "sensor_name": "ExPrs",
        "actual_reading": round(float(exprs_value), 4) if (exprs_provided and exprs_value is not None) else "Not Provided",
        "status": "Optional Alias of PrsEGR (redundant in training data; PrsEGR used for diagnosis)",
    }
    unsup_map = unsupported_inputs or {}
    unsupported_statuses = []
    for k, desc in UNSUPPORTED_SENSOR_DESCRIPTIONS.items():
        matched_val = "Not Provided"
        for uk, uv in unsup_map.items():
            if uk.lower().replace("_", "") == k.lower():
                matched_val = uv
                break
        unsupported_statuses.append({
            "sensor_name": k,
            "actual_reading": matched_val,
            "status": "Unsupported",
            "reason": desc,
        })

    ordered_statuses = [sensor_status_map[s] for s in BASE_SIGNALS]

    return {
        "abnormal_sensor_count": len(abnormal_sensors),
        "abnormal_sensors": abnormal_sensors,
        "secondary_correlated_count": len(secondary_correlated_sensors),
        "secondary_correlated_sensors": secondary_correlated_sensors,
        "normal_sensors_count": len(normal_sensors),
        "normal_sensors": normal_sensors,
        "elevated_watch_sensors": elevated_unconfirmed_sensors,
        "sensor_statuses": ordered_statuses,
        "operating_reference_inputs": operating_inputs_status,
        "optional_alias_status": optional_alias_status,
        "unsupported_sensors_status": unsupported_statuses,
        "diagnosis_scope_note": (
            f"Evaluated 15 target signals against Healthy training baselines (10 reliable primary, 5 contextual secondary) with peer-decoupled attribution; "
            f"2 operating inputs ({', '.join(OP_CORE_COLS)}) never receive fabricated sensor faults."
        ),
    }


def diagnose_partial_sensor_submission(
    rt: Any,
    provided_signals: dict[str, float | None],
    train_bounds: dict[str, tuple[float, float]],
    unsupported_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Diagnose individual provided sensors even when some of the 17 signals are 'Not Provided'.

    Never fabricates missing sensors:
    - Missing signals are explicitly reported as 'Not Provided'.
    - If EngRPM & EngTq are provided, uses Healthy operating-point baselines (op_models_)
      with honest limitation notes (cross-sensor baselines require all 17 signals).
    """
    rpm = provided_signals.get("EngRPM")
    tq = provided_signals.get("EngTq")
    has_op_core = rpm is not None and tq is not None

    range_warnings: list[str] = []
    for col, val in provided_signals.items():
        if val is not None and col in train_bounds:
            lo, hi = train_bounds[col]
            if val < lo or val > hi:
                range_warnings.append(
                    f"{col} outside training range [{lo:.3f}, {hi:.3f}] (observed {val:.3f})"
                )

    op_scaled = None
    if has_op_core:
        op_df = pd.DataFrame([{"EngRPM": float(rpm), "EngTq": float(tq)}])
        op_scaled = rt.op_scaler_.transform(rt._build_op_matrix(op_df, suffix=""))

    sensor_reports = []
    sensor_statuses = []
    abnormal_sensors = []
    not_provided = []

    for sig in BASE_SIGNALS:
        val = provided_signals.get(sig)
        spec = SENSOR_SPECS[sig]
        if val is None:
            not_provided.append(sig)
            sensor_reports.append({
                "sensor_name": sig,
                "actual_reading": "Not Provided",
                "status": "Not Provided",
                "limitation": "Sensor value not entered; no diagnosis generated.",
            })
            sensor_statuses.append({
                "sensor_name": sig,
                "status": "Not Provided",
                "diagnosability_tier": spec["tier"],
                "role_in_diagnosis": "not_provided",
                "actual_reading": "Not Provided",
                "expected_healthy_baseline": None,
                "measured_deviation": None,
                "explanation": f"{sig} was not submitted; no sensor value was imputed or fabricated.",
                "possible_causes": [],
                "recommended_inspection": ["Provide sensor reading to evaluate against Healthy baseline."],
                "suggested_actions": [],
                "maintenance_priority": "Low",
            })
            continue

        if sig in OP_CORE_COLS:
            lo, hi = train_bounds.get(sig, (None, None))
            in_range = True if (lo is None or hi is None) else (lo <= float(val) <= hi)
            sensor_reports.append({
                "sensor_name": sig,
                "actual_reading": round(float(val), 4),
                "status": "Operating Reference Input",
                "limitation": spec["description"],
            })
            sensor_statuses.append({
                "sensor_name": sig,
                "status": "Normal" if in_range else "Watch",
                "diagnosability_tier": "operating_reference",
                "role_in_diagnosis": "operating_reference_driver",
                "actual_reading": round(float(val), 4),
                "expected_healthy_baseline": None,
                "measured_deviation": None,
                "explanation": (
                    f"{sig} supplied as operating-point reference driver ({round(float(val), 4)}); "
                    + (f"within training bounds [{lo:.3f}, {hi:.3f}]." if in_range else f"outside training bounds [{lo:.3f}, {hi:.3f}] — check z-score scaling.")
                ),
                "possible_causes": [] if in_range else ["Input scaling differs from Healthy-standardized z-score training bounds."],
                "recommended_inspection": ["Verify standardized z-score scaling."] if not in_range else [],
                "suggested_actions": [],
                "maintenance_priority": "Low" if in_range else "Medium",
            })
            continue

        if not has_op_core:
            sensor_reports.append({
                "sensor_name": sig,
                "actual_reading": round(float(val), 4),
                "status": "Cannot Diagnose (Operating Context Missing)",
                "limitation": "EngRPM and/or EngTq are Not Provided, so Healthy operating baseline cannot be computed without fabricating engine load.",
            })
            sensor_statuses.append({
                "sensor_name": sig,
                "status": "Cannot Evaluate",
                "diagnosability_tier": spec["tier"],
                "role_in_diagnosis": "cannot_evaluate",
                "actual_reading": round(float(val), 4),
                "expected_healthy_baseline": None,
                "measured_deviation": None,
                "explanation": (
                    "EngRPM and/or EngTq are Not Provided, so Healthy operating-point baseline cannot be computed "
                    "without fabricating engine speed/load context."
                ),
                "possible_causes": [],
                "recommended_inspection": ["Provide both EngRPM and EngTq to enable operating-baseline evaluation."],
                "suggested_actions": [],
                "maintenance_priority": "Low",
            })
            continue

        op_exp = float(rt.op_models_[sig].predict(op_scaled)[0])
        op_std = float(rt.op_res_std_[sig])
        op_z = float((float(val) - op_exp) / op_std)
        op_p99 = float(spec["op_p99"])
        op_p95 = round(float(op_p99 * 0.78), 2)
        is_abn = abs(op_z) >= op_p99
        is_watch = (not is_abn) and (abs(op_z) >= op_p95)
        ui_status = "Abnormal" if is_abn else ("Watch" if is_watch else "Normal")

        baseline_obj = {
            "operating_point_expected": round(op_exp, 4),
            "operating_point_std": round(op_std, 4),
            "operating_point_healthy_r2": spec["op_r2"],
            "cross_sensor_expected": "Unavailable (partial submission)",
        }
        dev_obj = {
            "raw_delta_vs_op_expected": round(float(val) - op_exp, 4),
            "operating_point_residual_z": round(op_z, 3),
            "healthy_op_threshold_p95_z": op_p95,
            "healthy_op_threshold_p99_z": op_p99,
        }
        entry = {
            "sensor_name": sig,
            "actual_reading": round(float(val), 4),
            "diagnosability_tier": spec["tier"],
            "expected_healthy_baseline": baseline_obj,
            "measured_deviation": dev_obj,
            "status": "Abnormal (Operating-Baseline Only)" if is_abn else "Within Operating-Point Baseline",
            "limitation": "Partial sensor submission: cross-sensor consistency and full ML classification were NOT run because some of the 17 signals are Not Provided.",
        }
        sensor_reports.append(entry)
        expl = (
            f"{sig} reading ({float(val):.4f}) deviates by {op_z:+.2f} sigma from Healthy operating-point "
            f"baseline ({op_exp:.4f} ± {op_std:.4f}, OP_R2={spec['op_r2']:.3f}, p99={op_p99:.2f}). "
            "Cross-sensor confirmation unavailable due to missing peer sensors."
        )
        prio = (
            "Medium"
            if (is_abn and (range_warnings or spec["tier"] == "contextual_secondary" or abs(op_z) < op_p99 * 1.5))
            else ("High" if is_abn else "Low")
        )
        sensor_statuses.append({
            "sensor_name": sig,
            "status": ui_status,
            "diagnosability_tier": spec["tier"],
            "role_in_diagnosis": (
                "isolated_sensor_anomaly" if is_abn else ("watch_elevation" if is_watch else "within_tolerance")
            ),
            "actual_reading": round(float(val), 4),
            "expected_healthy_baseline": baseline_obj,
            "measured_deviation": dev_obj,
            "explanation": expl,
            "possible_causes": list(spec["possible_causes"]) if (is_abn or is_watch) else [],
            "recommended_inspection": list(spec["inspection_steps"]) if (is_abn or is_watch) else [],
            "suggested_actions": list(spec["corrective_actions"]) if is_abn else (["Monitor sensor trend."] if is_watch else ["No corrective action required."]),
            "maintenance_priority": prio,
        })
        if is_abn:
            abnormal_sensors.append({
                **entry,
                "status": "Abnormal",
                "role_in_diagnosis": "isolated_sensor_anomaly",
                "explanation": expl,
                "possible_causes": list(spec["possible_causes"]),
                "recommended_inspection": list(spec["inspection_steps"]),
                "suggested_actions": list(spec["corrective_actions"]),
                "maintenance_priority": prio,
            })

    unsup_map = unsupported_inputs or {}
    unsupported_statuses = []
    for k, desc in UNSUPPORTED_SENSOR_DESCRIPTIONS.items():
        matched = unsup_map.get(k, "Not Provided")
        unsupported_statuses.append({
            "sensor_name": k,
            "actual_reading": matched,
            "status": "Unsupported",
            "reason": desc,
        })

    return {
        "mode": "partial_operating_baseline_only",
        "full_ml_prediction_ran": False,
        "missing_required_signals": not_provided,
        "abnormal_sensor_count": len(abnormal_sensors),
        "abnormal_sensors": abnormal_sensors,
        "sensor_statuses": sensor_statuses,
        "sensor_reports": sensor_reports,
        "unsupported_sensors_status": unsupported_statuses,
        "range_warnings": range_warnings,
    }
