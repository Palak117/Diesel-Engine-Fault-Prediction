import json
import urllib.request
from pathlib import Path

ROOT = Path("C:/Users/PALAK/Desktop/AutoGuard_AI")
API_URL = "http://127.0.0.1:8000/api/v1"

# Load sample preset data for healthy baseline
presets_url = f"{API_URL}/sensors/presets"
with urllib.request.urlopen(presets_url) as resp:
    presets_data = json.loads(resp.read().decode())

healthy_sequence = [dict(s) for s in presets_data["presets"]["Healthy"]["steps"][:15]]
healthy_reading = dict(healthy_sequence[-1])

scenarios = [
    {
        "id": "scenario_a_healthy",
        "name": "Scenario A: Genuine Healthy Baseline",
        "description": "All 17 sensor signals from genuine healthy test split sequence cycle (Step 14)",
        "reading": dict(healthy_reading),
        "sequence": healthy_sequence,
        "injected_fault": "None (Healthy Baseline)",
        "expected_label": "Healthy"
    },
    {
        "id": "scenario_b_maf_only",
        "name": "Scenario B: MAF-Only Drift Fault",
        "description": "MAF injected at -2.30 z-score, remaining 16 signals nominal",
        "reading": {**healthy_reading, "MAF": -2.30},
        "sequence": [{**s} for s in healthy_sequence[:-1]] + [{**healthy_sequence[-1], "MAF": -2.30}],
        "injected_fault": "MAF Low Drift (-2.30 sigma)",
        "expected_label": "MAFLowDrift"
    },
    {
        "id": "scenario_c_map_only",
        "name": "Scenario C: MAP-Only Drift Fault",
        "description": "MAP injected at -2.40 z-score, remaining 16 signals nominal",
        "reading": {**healthy_reading, "MAP": -2.40},
        "sequence": [{**s} for s in healthy_sequence[:-1]] + [{**healthy_sequence[-1], "MAP": -2.40}],
        "injected_fault": "MAP Low Drift (-2.40 sigma)",
        "expected_label": "MAPLowDrift"
    },
    {
        "id": "scenario_d_combined_maf_map",
        "name": "Scenario D: Combined MAF & MAP Fault",
        "description": "Simultaneous MAF = -2.30 and MAP = -2.40, remaining 15 signals nominal",
        "reading": {**healthy_reading, "MAF": -2.30, "MAP": -2.40},
        "sequence": [{**s} for s in healthy_sequence[:-1]] + [{**healthy_sequence[-1], "MAF": -2.30, "MAP": -2.40}],
        "injected_fault": "Compound Multi-Fault (MAF -2.30 sigma + MAP -2.40 sigma)",
        "expected_label": "Compound (MAF + MAP Drift)"
    }
]

detailed_outputs = []

for sc in scenarios:
    # 1. Single reading without history context
    payload_single = {
        "engine_id": f"ENG-AUDIT-{sc['id'].upper()}",
        "input_mode": "standardized_zscore",
        "reading": sc["reading"],
        "use_history_context": False,
        "save_to_history": False
    }
    req_single = urllib.request.Request(
        f"{API_URL}/predict",
        data=json.dumps(payload_single).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req_single) as resp:
        res_single = json.loads(resp.read().decode())

    # 2. Sequence with 15 context steps
    payload_seq = {
        "engine_id": f"ENG-AUDIT-{sc['id'].upper()}-SEQ",
        "input_mode": "standardized_zscore",
        "sequence": sc["sequence"],
        "save_to_history": False
    }
    req_seq = urllib.request.Request(
        f"{API_URL}/predict",
        data=json.dumps(payload_seq).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req_seq) as resp:
        res_seq = json.loads(resp.read().decode())

    def parse_api_response(data, context_enabled):
        diag = data.get("sensor_diagnostics", {})
        subsystems = data.get("component_health", [])
        maint = data.get("maintenance", {})
        consistency = data.get("fault_evidence_consistency", {})

        # Parse individual sensors
        sensors_summary = {}
        all_sensors = diag.get("all_sensors", [])
        for s in all_sensors:
            s_name = s.get("sensor_name")
            sensors_summary[s_name] = {
                "status": s.get("status"),
                "diagnostic_role": s.get("diagnostic_role"),
                "op_res_z": s.get("operating_point_residual_z"),
                "raw_xs_z": s.get("cross_sensor_residual_z"),
                "decoupled_xs_z": s.get("decoupled_cross_sensor_residual_z"),
                "coupled_to": s.get("coupled_to_driver")
            }

        subsystems_summary = {}
        for sub in subsystems:
            sub_id = sub.get("subsystem_id")
            subsystems_summary[sub_id] = {
                "subsystem_name": sub.get("subsystem_name"),
                "status": sub.get("status"),
                "health_score": sub.get("health_score"),
                "derivation_explanation": sub.get("derivation_explanation"),
                "abnormal_signals": sub.get("abnormal_signals", []),
                "watch_signals": sub.get("watch_signals", [])
            }

        return {
            "historical_context_enabled": context_enabled,
            "overall_condition": data.get("condition"),
            "fault_probability": data.get("fault_probability"),
            "binary_confidence": data.get("binary_confidence"),
            "binary_threshold": data.get("binary_threshold"),
            "predicted_fault_category": data.get("predicted_fault_category"),
            "multiclass_confidence": data.get("multiclass_confidence"),
            "class_probabilities": data.get("class_probabilities", {}),
            "sensor_counts": {
                "abnormal": diag.get("abnormal_sensor_count", 0),
                "secondary_correlated": len(diag.get("secondary_correlated_sensors", [])),
                "watch": diag.get("watch_sensors_count", 0),
                "normal": diag.get("normal_sensors_count", 0)
            },
            "abnormal_sensors": [s.get("sensor_name") for s in diag.get("abnormal_sensors", [])],
            "secondary_correlated_sensors": [s.get("sensor_name") for s in diag.get("secondary_correlated_sensors", [])],
            "individual_sensors": sensors_summary,
            "subsystems": subsystems_summary,
            "fault_evidence": {
                "consistency_status": consistency.get("consistency_status"),
                "supporting_evidence": consistency.get("supporting_evidence", []),
                "conflicting_evidence": consistency.get("conflicting_evidence", []),
                "evidence_summary": consistency.get("evidence_summary")
            },
            "maintenance": {
                "priority": maint.get("priority"),
                "suspected_fault": maint.get("suspected_fault"),
                "what_to_inspect": maint.get("what_to_inspect"),
                "suggested_actions": maint.get("suggested_actions", []),
                "sensor_recommendations": maint.get("sensor_maintenance_recommendations", []),
                "subsystem_recommendations": maint.get("subsystem_maintenance_recommendations", [])
            }
        }

    detailed_outputs.append({
        "scenario_id": sc["id"],
        "scenario_name": sc["name"],
        "description": sc["description"],
        "injected_fault": sc["injected_fault"],
        "expected_label": sc["expected_label"],
        "exact_inputs": sc["reading"],
        "single_reading_no_context": parse_api_response(res_single, context_enabled=False),
        "sequence_with_15_context": parse_api_response(res_seq, context_enabled=True)
    })

out_path = ROOT / "scratch" / "four_scenarios_deployed_output.json"
out_path.write_text(json.dumps(detailed_outputs, indent=2), encoding="utf-8")
print(f"Parsed and written successfully to {out_path}")
