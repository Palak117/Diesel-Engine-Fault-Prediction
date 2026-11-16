import urllib.request
import json

sample_4 = {
  "EngRPM": 0.747153,
  "EngTq": -0.150168,
  "TempEGR": 0.002979,
  "TempCoEGR": 0.031926,
  "PrsEGR": 0.100864,
  "EGR_position_desired": 27.31102,
  "MAF": -0.90914,
  "MAP": -0.083754,
  "HPCInPrs": -0.104095,
  "HPCOutTemp": -0.189987,
  "CACOutTemp": 0.148803,
  "InTemp": 0.240302,
  "InThrPos": 0.497465,
  "ExTemp": -0.095686,
  "LPTOutTemp": 0.046293,
  "O2concEx": -0.220956,
  "NOxconcEx": -0.392289
}

req_no_ctx = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/predict",
    data=json.dumps({
        "engine_id": "ENG-CLEAN-TEST-4",
        "input_mode": "standardized_zscore",
        "reading": sample_4,
        "use_history_context": False,
        "save_to_history": False
    }).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_no_ctx = json.loads(urllib.request.urlopen(req_no_ctx).read().decode())

print("=== SAMPLE 4 (MAFLowDrift_80) WITHOUT HISTORY CONTEXT ===")
print("Condition:", res_no_ctx.get("condition"))
print("Fault Prob:", res_no_ctx.get("fault_probability"))
print("Predicted Category:", res_no_ctx.get("predicted_fault_category"))
print("Multiclass Confidence:", res_no_ctx.get("multiclass_confidence"))
print("Abnormal Sensors:", [s["sensor_name"] for s in res_no_ctx.get("sensor_diagnostics", {}).get("abnormal_sensors", [])])
print("Watch Sensors:", [s["sensor_name"] for s in res_no_ctx.get("sensor_diagnostics", {}).get("watch_sensors", [])])
print("Maintenance Suspected:", res_no_ctx.get("maintenance", {}).get("suspected_fault"))

