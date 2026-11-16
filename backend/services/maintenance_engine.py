"""Predictive Maintenance Rule & Evidence Engine for AutoGuard AI V2.

Translates ML binary/multiclass outputs, class probabilities, and Healthy-baseline
physics residuals into actionable maintenance priorities, component inspections,
evidence warnings, and human-readable diagnostic explanations.

NOTE ON THRESHOLDS:
Residual thresholds below (xs_res_l2_norm >= 2.8, max_abs_residual >= 3.5) were
grounded strictly on training-split quantiles (Healthy train p99 = 2.78, Faulty
train p90 = 3.98) without touching the chronological test set.
"""

from __future__ import annotations

from typing import Any


FAULT_KNOWLEDGE_BASE: dict[str, dict[str, Any]] = {
    "Healthy": {
        "title": "Healthy Operating Baseline",
        "base_priority": "Low",
        "inspection": "No corrective inspection required. Maintain routine preventive maintenance schedule.",
        "actions": [
            "Continue normal engine operation and automated telemetry logging.",
            "Review sensor drift trends during the next scheduled inspection interval.",
        ],
        "primary_sensors": ["EngRPM", "MAF", "MAP", "ExTemp", "PrsEGR"],
    },
    "EGVClog_10": {
        "title": "Suspected Severe EGR Valve Restriction (~10% Effective Flow)",
        "base_priority": "Critical",
        "inspection": "Promptly inspect EGR valve, EGR cooler passages, and differential EGR pressure before parts replacement.",
        "actions": [
            "Physically inspect EGR valve pintle/flap for heavy soot or carbon sticking.",
            "Inspect EGR cooler core and EGR piping for flow blockage; clean or service if restricted.",
            "Verify EGR actuator tracking against EGR_position_desired using diagnostic scan tool.",
            "Confirm EGR thermal/NOx balance returns to baseline after maintenance.",
        ],
        "primary_sensors": ["TempEGR", "TempCoEGR", "PrsEGR", "NOxconcEx", "EGR_position_desired"],
    },
    "EGVClog_20": {
        "title": "Suspected Moderate EGR Valve Restriction (~20% Effective Flow)",
        "base_priority": "High",
        "inspection": "Inspect EGR valve assembly, EGR cooler passages, and actuator feedback.",
        "actions": [
            "Perform diagnostic test of EGR flow and schedule valve deposit cleaning if restriction is verified.",
            "Compare EGR temperature drop across the EGR cooler (TempEGR vs TempCoEGR).",
            "Verify EGR actuator response across low- and mid-load operating regimes.",
        ],
        "primary_sensors": ["TempEGR", "TempCoEGR", "PrsEGR", "NOxconcEx", "EGR_position_desired"],
    },
    "EGVClog_30": {
        "title": "Suspected Early / Mild EGR Valve Restriction (~30% Effective Flow)",
        "base_priority": "Medium",
        "inspection": "Check EGR passage cleanliness and monitor exhaust NOx / EGR thermal residuals.",
        "actions": [
            "Schedule preventive EGR valve inspection at the next planned service interval.",
            "Track TempEGR, NOxconcEx, and O2concEx residuals over 10+ step duty-cycle logs.",
        ],
        "primary_sensors": ["TempEGR", "TempCoEGR", "PrsEGR", "NOxconcEx"],
    },
    "MAFLowDrift_70": {
        "title": "Suspected Severe MAF Sensor Low-Drift (~70% Nominal Reading)",
        "base_priority": "Critical",
        "inspection": "Verify Mass Air Flow (MAF) reading against reference airflow / wiring and inspect intake tract.",
        "actions": [
            "Inspect MAF sensing element for oil/dust contamination and verify harness/reference voltage before replacing sensor.",
            "Pressure/smoke-test pre-turbo intake ducting and clamps for unmetered air leaks or tears.",
            "Clean or replace MAF sensor only if physical testing confirms out-of-spec drift; then reset air adaptations.",
        ],
        "primary_sensors": ["MAF", "HPCInPrs", "InThrPos", "O2concEx", "MAP"],
    },
    "MAFLowDrift_80": {
        "title": "Suspected Moderate MAF Sensor Low-Drift (~80% Nominal Reading)",
        "base_priority": "High",
        "inspection": "Inspect MAF sensor calibration, connector integrity, and intake air filtration path.",
        "actions": [
            "Cross-check measured MAF against speed-density airflow implied by MAP and EngRPM.",
            "Inspect air filter restriction and clean MAF element if contaminated.",
        ],
        "primary_sensors": ["MAF", "MAP", "InThrPos", "O2concEx"],
    },
    "MAFLowDrift_90": {
        "title": "Suspected Mild MAF Sensor Low-Drift (~90% Nominal Reading)",
        "base_priority": "Medium",
        "inspection": "Verify MAF signal consistency against boost pressure and throttle position.",
        "actions": [
            "Inspect air filter element and MAF connector cleanliness at next scheduled maintenance.",
            "Continue monitoring MAF cross-sensor residual trend over sequential recordings.",
        ],
        "primary_sensors": ["MAF", "MAP", "InThrPos"],
    },
    "MAPLowDrift_70": {
        "title": "Suspected Severe MAP Sensor Low-Drift (~70% Nominal Reading)",
        "base_priority": "Critical",
        "inspection": "Promptly verify Manifold Absolute Pressure (MAP) sensor output, boost hoses, and turbo control.",
        "actions": [
            "Bench-verify MAP output at key-on engine-off and check intake port for soot blockage before replacing sensor.",
            "Pressure-test charge air cooler (CAC) and boost piping for leaks causing low manifold pressure.",
            "Verify VGT/turbocharger actuator operation and HPC/LPT temperatures.",
        ],
        "primary_sensors": ["MAP", "HPCInPrs", "PrsEGR", "HPCOutTemp", "LPTOutTemp"],
    },
    "MAPLowDrift_80": {
        "title": "Suspected Moderate MAP Sensor Low-Drift (~80% Nominal Reading)",
        "base_priority": "High",
        "inspection": "Inspect MAP sensor calibration, wiring harness, and charge-air boost couplings.",
        "actions": [
            "Check MAP reference voltage, ground continuity, and port cleanliness.",
            "Inspect CAC outlet hoses and intake manifold seals for boost seepage.",
        ],
        "primary_sensors": ["MAP", "PrsEGR", "HPCInPrs", "CACOutTemp"],
    },
    "MAPLowDrift_90": {
        "title": "Suspected Mild MAP Sensor Low-Drift (~90% Nominal Reading)",
        "base_priority": "Medium",
        "inspection": "Monitor MAP vs compressor/EGR pressure balance under mid-to-high load.",
        "actions": [
            "Verify MAP sensor accuracy at next service interval before replacing components.",
            "Track boost residuals (MAP, PrsEGR, HPCInPrs) for escalating divergence.",
        ],
        "primary_sensors": ["MAP", "PrsEGR", "HPCInPrs"],
    },
}


def build_maintenance_recommendation(
    condition: str,
    fault_probability: float,
    predicted_fault_category: str,
    multiclass_confidence: float,
    signal_values: dict[str, float],
    xs_residuals: dict[str, float],
    op_residuals: dict[str, float],
    health_residual_norm: float,
    range_warnings: list[str],
    temporal_context_rows: int = 1,
    consistency_status: str | None = None,
    component_health: list[dict[str, Any]] | None = None,
    sensor_diagnostics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate structured predictive-maintenance output grounded in ML evidence."""
    max_abs_res = max((abs(v) for v in xs_residuals.values()), default=0.0)
    strong_residual_evidence = (health_residual_norm >= 2.8) or (max_abs_res >= 3.5)
    evidence_warnings: list[str] = []

    if range_warnings:
        evidence_warnings.append(
            "Out-of-training-range inputs detected. Verify standardized z-score scaling/units "
            "before taking mechanical action on classifier outputs."
        )
    if temporal_context_rows < 5:
        evidence_warnings.append(
            f"Only {temporal_context_rows} sequential reading(s) used (roll_std=0, diff=0). "
            "Severity isolation accuracy drops on isolated snapshots; submit 10+ consecutive steps for verification."
        )

    # Case 1: Binary flags Faulty while Multiclass argmax says Healthy
    if condition == "Faulty" and predicted_fault_category == "Healthy":
        abn_list = [s["sensor_name"] for s in (sensor_diagnostics or {}).get("abnormal_sensors", [])]
        if len(abn_list) > 1:
            effective_fault = f"Compound Sensor Fault ({', '.join(abn_list)})"
            abn_entries = (sensor_diagnostics or {}).get("abnormal_sensors", [])
            priority = "Critical" if any(s.get("maintenance_priority") == "Critical" for s in abn_entries) else "High"
            inspection = (
                f"Simultaneous primary sensor anomalies verified on {', '.join(abn_list)}. "
                "Supervised 9-class MLP is trained exclusively on single-fault categories; "
                "inspect the identified primary abnormal sensors and common air/boost path."
            )
            actions = [
                f"Inspect {s} connector, wiring harness, and sensor calibration." for s in abn_list
            ] + [
                "Inspect shared pre-turbo and charge-air piping for common boost/intake leaks.",
                "Capture 10+ sequential readings across engine load after resolving primary sensors.",
            ]
            primary_list = list(abn_list)
            evidence_warnings.append(
                f"Compound multi-sensor fault: {', '.join(abn_list)} show confirmed primary abnormalities."
            )
        else:
            effective_fault = "Undifferentiated Engine Anomaly (Binary Fault Triggered)"
            priority = "High" if (fault_probability >= 0.90 and strong_residual_evidence) else "Medium"
            inspection = (
                "Inspect the highest-residual sensor subsystems listed below and capture a 10+ step "
                "operating sequence to isolate fault type before replacing parts."
            )
            actions = [
                "Perform diagnostic scan focusing on top deviating cross-sensor channels.",
                "Verify sensor plausibility against physical ambient/idle reference values.",
                "Log 10+ sequential telemetry steps across varied load to disambiguate fault category.",
            ]
            primary_list = sorted(xs_residuals.keys(), key=lambda s: abs(xs_residuals[s]), reverse=True)[:5]
            evidence_warnings.append(
                "Model disagreement: binary classifier exceeded fault threshold while 10-class diagnosis favored Healthy."
            )

    # Case 2: Reverse disagreement (Binary = Healthy while Multiclass != Healthy)
    elif condition == "Healthy" and predicted_fault_category != "Healthy":
        effective_fault = (
            f"Unconfirmed / Conflicting Pattern ({predicted_fault_category} vs Healthy Screening)"
        )
        # Never escalate to Critical when binary screening indicates Healthy
        if multiclass_confidence >= 0.70 and strong_residual_evidence and not range_warnings:
            priority = "Medium"
        else:
            priority = "Low"
        inspection = (
            f"Do not replace {predicted_fault_category.split('_')[0]} hardware yet. Verify telemetry "
            "with additional sequential readings because binary fault screening remains Healthy."
        )
        actions = [
            "Continue monitoring top residual channels over a 10+ step sequence to verify persistence.",
            f"If fault probability rises above threshold on repeat runs, inspect {predicted_fault_category} circuit.",
        ]
        kb_ref = FAULT_KNOWLEDGE_BASE.get(predicted_fault_category, FAULT_KNOWLEDGE_BASE["Healthy"])
        primary_list = list(kb_ref["primary_sensors"])
        evidence_warnings.append(
            f"Model disagreement: binary fault probability is low ({fault_probability:.1%}) while "
            f"multiclass argmax leaned toward {predicted_fault_category}. Treat as unconfirmed watch signal."
        )

    # Case 3: Agreement (both Healthy, or both Faulty)
    else:
        effective_fault = predicted_fault_category
        kb = FAULT_KNOWLEDGE_BASE.get(effective_fault, FAULT_KNOWLEDGE_BASE["Healthy"])
        priority = kb["base_priority"]

        if condition == "Healthy" and health_residual_norm >= 2.8 and not range_warnings:
            priority = "Medium"
            evidence_warnings.append(
                f"Both classifiers indicate Healthy, but cross-sensor residual norm ({health_residual_norm:.2f}) "
                "exceeds the Healthy training 99th percentile (2.78); monitor sensor calibration."
            )
        elif condition == "Faulty" and effective_fault in ("EGVClog_30", "MAFLowDrift_90", "MAPLowDrift_90"):
            if (health_residual_norm >= 4.0 or fault_probability >= 0.95) and strong_residual_evidence:
                priority = "High"

        if condition == "Faulty" and not strong_residual_evidence and fault_probability < 0.85:
            evidence_warnings.append(
                f"Moderate classifier evidence (residual norm {health_residual_norm:.2f}, max |z| {max_abs_res:.2f}); "
                "confirm fault physically with diagnostic gauges before component replacement."
            )

        inspection = kb["inspection"]
        actions = list(kb["actions"])
        primary_list = list(kb["primary_sensors"])

    # Guard against out-of-range input falsely triggering urgent Critical repair tickets
    if range_warnings and priority == "Critical":
        priority = "High"
        actions = [
            "FIRST verify sensor units/scaling against training bounds before acting on urgent fault alert.",
            *actions,
        ]

    # Merge top actual residual sensors + domain sensors
    top_by_res = sorted(xs_residuals.keys(), key=lambda s: abs(xs_residuals[s]), reverse=True)[:4]
    ordered_sensors: list[str] = []
    for s in [*top_by_res, *primary_list]:
        if s in signal_values and s not in ordered_sensors:
            ordered_sensors.append(s)

    relevant_sensors = []
    for s in ordered_sensors[:6]:
        xs_z = round(float(xs_residuals.get(s, 0.0)), 3)
        op_z = round(float(op_residuals.get(s, 0.0)), 3)
        if abs(xs_z) >= 3.0:
            note = f"Strong physical inconsistency ({xs_z:+.2f} sigma vs healthy peer sensors)"
        elif abs(xs_z) >= 1.5:
            note = f"Moderate deviation ({xs_z:+.2f} sigma vs healthy peer sensors)"
        else:
            note = f"Within nominal band ({xs_z:+.2f} sigma)"
        relevant_sensors.append({
            "sensor": s,
            "value": round(float(signal_values[s]), 4),
            "cross_sensor_residual_z": xs_z,
            "operating_residual_z": op_z,
            "status_note": note,
        })

    top_ev = ", ".join(
        f"{item['sensor']} ({item['cross_sensor_residual_z']:+.2f}z)"
        for item in relevant_sensors[:3]
    )

    if condition == "Healthy" and effective_fault == "Healthy":
        explanation = (
            f"Binary screening classifies the engine as Healthy (fault probability {fault_probability:.1%}) "
            f"and 10-class diagnosis confirms Healthy (confidence {multiclass_confidence:.1%}). "
            f"Cross-sensor residual norm is {health_residual_norm:.2f}; largest deviations are {top_ev}."
        )
    elif condition == "Healthy":
        explanation = (
            f"Binary screening classifies the engine as Healthy (fault probability {fault_probability:.1%}), "
            f"contradicting the multiclass lean toward {predicted_fault_category} ({multiclass_confidence:.1%}). "
            f"Do not assume component failure; monitor residual norm ({health_residual_norm:.2f}) and top signals: {top_ev}."
        )
    else:
        explanation = (
            f"Engine flagged {condition} (binary fault probability {fault_probability:.1%}). "
            f"Indicated pattern: {effective_fault} (multiclass confidence {multiclass_confidence:.1%}, "
            f"residual norm {health_residual_norm:.2f}). Key sensor evidence relative to Healthy baselines: {top_ev}. "
            "Verify physically before part replacement."
        )

    if evidence_warnings:
        explanation += f" Evidence notes: {' '.join(evidence_warnings)}"

    if condition == "Healthy" and effective_fault == "Healthy" and not strong_residual_evidence:
        fault_confirmation_status = "Healthy Baseline (No Fault Detected)"
        what_to_inspect = "Routine preventive telemetry monitoring only."
        why_inspect = (
            f"All monitored signals align closely with Healthy expectations (residual norm {health_residual_norm:.2f})."
        )
    elif consistency_status in ("Conflicting Evidence", "Insufficient Evidence"):
        fault_confirmation_status = f"Suspected / Unconfirmed ({consistency_status})"
        what_to_inspect = (
            f"Top deviating channels ({top_ev}) and sensor/wiring calibration for {predicted_fault_category}."
        )
        why_inspect = (
            "ML classification and cross-sensor physical residuals do not fully agree; physical diagnostic "
            "verification must resolve the discrepancy before any hardware repair."
        )
    elif condition == "Faulty":
        fault_confirmation_status = "Suspected Fault (Pending Physical Inspection)"
        what_to_inspect = inspection
        why_inspect = (
            f"Binary classifier flagged Faulty ({fault_probability:.1%}) matching {effective_fault} "
            f"with elevated physical deviations ({top_ev}, norm={health_residual_norm:.2f})."
        )
    else:
        fault_confirmation_status = "Suspected Outlier (Watch Advisory)"
        what_to_inspect = f"Inspect calibration/plausibility of elevated channels ({top_ev})."
        why_inspect = (
            f"Minor or isolated residual exceedance observed (norm {health_residual_norm:.2f}) while ML condition remains Healthy."
        )

    inspection_order = [f"{idx + 1}. {step}" for idx, step in enumerate(actions)]
    no_replacement_rule = (
        "Never replace physical components solely on the basis of statistical residuals or ML probabilities; "
        "confirm physical hardware failure by harness/continuity check, bench test, or pressure/flow gauge first."
    )

    sensor_maintenance_recommendations = build_sensor_maintenance_recommendations(sensor_diagnostics)
    subsystem_maintenance_recommendations = build_subsystem_maintenance_recommendations(component_health, condition)

    return {
        "suspected_fault": effective_fault,
        "fault_confirmation_status": fault_confirmation_status,
        "priority": priority,
        "what_to_inspect": what_to_inspect,
        "why_inspect": why_inspect,
        "inspection_order": inspection_order,
        "no_replacement_rule": no_replacement_rule,
        "recommended_inspection": inspection,
        "suggested_actions": actions,
        "relevant_sensors": relevant_sensors,
        "evidence_warnings": evidence_warnings,
        "explanation": explanation,
        "sensor_maintenance_recommendations": sensor_maintenance_recommendations,
        "subsystem_maintenance_recommendations": subsystem_maintenance_recommendations,
    }


SENSOR_TO_SUBSYSTEM: dict[str, str] = {
    "TempEGR": "EGR Valve & Cooler Subsystem",
    "TempCoEGR": "EGR Valve & Cooler Subsystem",
    "PrsEGR": "EGR Valve & Cooler Subsystem",
    "EGR_position_desired": "EGR Valve & Cooler Subsystem",
    "MAF": "Air Intake & MAF Metering",
    "InThrPos": "Air Intake & MAF Metering",
    "InTemp": "Air Intake & MAF Metering",
    "MAP": "Turbocharger & Boost / MAP",
    "HPCInPrs": "Turbocharger & Boost / MAP",
    "HPCOutTemp": "Turbocharger & Boost / MAP",
    "CACOutTemp": "Turbocharger & Boost / MAP",
    "ExTemp": "Exhaust & Emissions Monitoring",
    "LPTOutTemp": "Exhaust & Emissions Monitoring",
    "O2concEx": "Exhaust & Emissions Monitoring",
    "NOxconcEx": "Exhaust & Emissions Monitoring",
    "EngRPM": "Operating Reference Baseline",
    "EngTq": "Operating Reference Baseline",
}

SUBSYSTEM_ACTIONS: dict[str, dict[str, Any]] = {
    "egr_subsystem": {
        "name": "EGR Valve & Cooler Subsystem",
        "default_issue": "EGR Flow Imbalance / Gas Recirculation Anomaly",
        "actions": [
            "Inspect EGR valve pintle and flap for carbon buildup or mechanical binding.",
            "Measure differential temperature across EGR cooler (TempEGR vs TempCoEGR).",
            "Perform smoke test on EGR pipework and check EGR valve position sensor feedback.",
            "Verify exhaust backpressure and NOx sensor plausibility.",
        ],
        "pre_replacement_verification": "Confirm mechanical valve sticking with bi-directional scan tool command; clean carbon deposits before replacing EGR valve.",
    },
    "intake_maf_subsystem": {
        "name": "Air Intake & MAF Metering",
        "default_issue": "Intake Metering Deviation / Unmetered Air Ingress",
        "actions": [
            "Inspect air filter element for restriction or dust breakthrough.",
            "Pressure-test intake tract between MAF and throttle body for tears, unmetered air leaks, or loose clamps.",
            "Inspect MAF sensing element (hot-wire / hot-film) for oil contamination or dirt fouling.",
            "Check throttle plate response and InThrPos calibration.",
        ],
        "pre_replacement_verification": "Perform smoke test for vacuum/boost leaks and clean MAF element with approved sensor cleaner; verify speed-density correlation before replacing MAF.",
    },
    "boost_map_subsystem": {
        "name": "Turbocharger & Boost / MAP",
        "default_issue": "Boost Pressure Discrepancy / Turbo Charging Circuit Anomaly",
        "actions": [
            "Inspect MAP sensor pressure tapping for soot clogging.",
            "Pressure-test charge air cooler (CAC), intercooler hoses, and couplings for boost leaks.",
            "Check turbocharger wastegate or VGT variable nozzle actuator travel and vacuum/electronic lines.",
            "Inspect compressor inlet ducting and measure high-pressure compressor temperature rise.",
        ],
        "pre_replacement_verification": "Perform pressure decay test on boost system and verify MAP reading against mechanical barometric gauge before replacing turbocharger or MAP sensor.",
    },
    "exhaust_subsystem": {
        "name": "Exhaust & Emissions Monitoring",
        "default_issue": "Exhaust Thermal / Lambda / Emissions Imbalance",
        "actions": [
            "Inspect exhaust manifold and downpipe gaskets for exhaust gas leaks ahead of sensors.",
            "Verify pre- and post-turbine temperature sensors (ExTemp, LPTOutTemp) against expected exhaust enthalpy drop.",
            "Inspect wideband O2 sensor and NOx sensor harnesses for heat damage or connector corrosion.",
            "Check DPF / catalyst differential pressure and regeneration history.",
        ],
        "pre_replacement_verification": "Verify physical exhaust gas temperatures with infrared pyrometer; verify lambda reading with calibrated external gas analyzer before replacing sensors.",
    },
}


def build_sensor_maintenance_recommendations(
    sensor_diagnostics: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Build sensor-level maintenance recommendations for any Abnormal or Watch sensors."""
    if not sensor_diagnostics:
        return []
    statuses = sensor_diagnostics.get("sensor_statuses", [])
    recs: list[dict[str, Any]] = []
    for s in statuses:
        status = s.get("status")
        if status not in ("Abnormal", "Watch"):
            continue
        name = s.get("sensor_name", "")
        subsystem = SENSOR_TO_SUBSYSTEM.get(name, "Engine Sensor")
        val = s.get("value")
        res_z = s.get("residual_z", 0.0)
        p95 = s.get("xs_p95", 2.0)
        p99 = s.get("xs_p99", 3.0)
        tier = s.get("tier", "secondary")

        if status == "Abnormal":
            prio = "High" if tier == "reliable_primary" else "Medium"
            reason = (
                f"{name} cross-sensor residual ({res_z:+.2f}z) exceeds the 99th percentile healthy threshold "
                f"(p99 = {p99:.2f}z), indicating a significant physical discrepancy."
            )
        else:
            prio = "Medium" if tier == "reliable_primary" else "Low"
            reason = (
                f"{name} cross-sensor residual ({res_z:+.2f}z) exceeds the 95th percentile baseline "
                f"(p95 = {p95:.2f}z) without crossing the p99 abnormality threshold."
            )

        what_to_inspect = (
            f"Inspect {name} connector pins, wiring harness for chafing/corrosion, reference voltage/ground continuity, "
            f"and physical sensor port/sampling orifice for soot, carbon, or debris."
        )

        inspection_order = [
            f"Step 1 (Electrical & Harness): Inspect {name} harness connector for bent pins, water ingress, or loose terminal grip; check 5V reference and sensor ground.",
            f"Step 2 (Port & Mechanical Sampling): Inspect sensor port, sensing tip, or pressure line for carbon buildup, oil coating, or blockage.",
            f"Step 3 (Plausibility & Cross-Check): Perform key-on engine-off (KOEO) signal sanity check against ambient reference, and cross-check against physical master gauge.",
        ]

        no_replacement_rule = (
            f"Do NOT replace {name} without confirming physical sensor failure or circuit fault first. "
            "Residual deviations frequently stem from aerodynamic leaks, mechanical fouling, or upstream circuit anomalies rather than sensor element breakdown."
        )

        recs.append({
            "sensor_name": name,
            "status": status,
            "subsystem": subsystem,
            "priority": prio,
            "current_value": val,
            "residual_z": res_z,
            "diagnostic_reason": reason,
            "what_to_inspect": what_to_inspect,
            "inspection_order": inspection_order,
            "possible_causes": s.get("possible_causes", []),
            "inspection_steps": s.get("inspection_steps", []),
            "corrective_actions": s.get("corrective_actions", []),
            "no_replacement_rule": no_replacement_rule,
        })
    return recs


def build_subsystem_maintenance_recommendations(
    component_health: list[dict[str, Any]] | None,
    condition: str = "Healthy",
) -> list[dict[str, Any]]:
    """Build subsystem-level predictive maintenance recommendations for all 4 subsystems."""
    if not component_health:
        return []
    recs: list[dict[str, Any]] = []
    for comp in component_health:
        sub_id = comp.get("subsystem_id", "")
        sub_info = SUBSYSTEM_ACTIONS.get(sub_id)
        if not sub_info:
            continue
        status = comp.get("status", "Normal")
        name = comp.get("name", sub_info["name"])
        abn = comp.get("abnormal_sensors_in_subsystem", [])
        watch = comp.get("watch_sensors_in_subsystem", [])
        norm = comp.get("normal_sensors_in_subsystem", [])
        rms_z = comp.get("residual_rms_z", 0.0)
        health_score = comp.get("health_score", 100.0)

        if status == "Abnormal":
            prio = "Critical" if condition == "Faulty" and len(abn) >= 2 else "High"
            suspected_issue = f"{sub_info['default_issue']} (Abnormal: {', '.join(abn)})"
        elif status == "Watch":
            prio = "Medium"
            suspected_issue = f"Subsystem Drift Advisory ({', '.join(watch) if watch else f'Elevated RMS {rms_z:.2f}z'})"
        else:
            prio = "Low"
            suspected_issue = "Subsystem Operating Within Normal Baseline"

        actions = list(sub_info["actions"])
        if status == "Normal":
            actions = [
                f"Continue routine preventive monitoring of {name}.",
                "Inspect air filters, fluid levels, and harness integrity during scheduled service intervals.",
            ]

        recs.append({
            "subsystem_id": sub_id,
            "subsystem_name": name,
            "status": status,
            "health_score": health_score,
            "residual_rms_z": rms_z,
            "priority": prio,
            "suspected_issue": suspected_issue,
            "abnormal_sensors": abn,
            "watch_sensors": watch,
            "normal_sensors": norm,
            "recommended_actions": actions,
            "pre_replacement_verification": sub_info["pre_replacement_verification"],
            "derivation_explanation": comp.get("derivation_explanation", ""),
        })
    return recs
