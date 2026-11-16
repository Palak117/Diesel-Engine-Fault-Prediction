import urllib.request
import json

sample_3 = {
  "EngRPM": 0.69061,
  "EngTq": 0.501432,
  "TempEGR": 0.446566,
  "TempCoEGR": -0.136336,
  "PrsEGR": 0.141992,
  "EGR_position_desired": 74.99999,
  "MAF": 0.470612,
  "MAP": 0.257755,
  "HPCInPrs": 0.178845,
  "HPCOutTemp": 0.3132,
  "CACOutTemp": 0.389658,
  "InTemp": -0.239532,
  "InThrPos": -1.361128,
  "ExTemp": 0.547708,
  "LPTOutTemp": 0.688873,
  "O2concEx": -0.345853,
  "NOxconcEx": 0.592729
}

# 1. Test without history context (isolated row, just like model was trained on)
req_no_ctx = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/predict",
    data=json.dumps({
        "engine_id": "ENG-CLEAN-TEST",
        "input_mode": "standardized_zscore",
        "reading": sample_3,
        "use_history_context": False,
        "save_to_history": False
    }).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_no_ctx = json.loads(urllib.request.urlopen(req_no_ctx).read().decode())

# 2. Test WITH ENG-001 contaminated history
req_with_ctx = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/predict",
    data=json.dumps({
        "engine_id": "ENG-001",
        "input_mode": "standardized_zscore",
        "reading": sample_3,
        "use_history_context": True,
        "save_to_history": False
    }).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_with_ctx = json.loads(urllib.request.urlopen(req_with_ctx).read().decode())

print("=== WITHOUT HISTORY CONTEXT (Clean Single Snapshot) ===")
print("Condition:", res_no_ctx.get("condition"))
print("Fault Prob:", res_no_ctx.get("fault_probability"))
print("Predicted Category:", res_no_ctx.get("predicted_fault_category"))
print("Multiclass Confidence:", res_no_ctx.get("multiclass_confidence"))
print("Abnormal Sensors:", [s["sensor_name"] for s in res_no_ctx.get("sensor_diagnostics", {}).get("abnormal_sensors", [])])
print("Range Warnings:", res_no_ctx.get("range_warnings"))

print("\n=== WITH CONTAMINATED ENG-001 HISTORY CONTEXT ===")
print("Condition:", res_with_ctx.get("condition"))
print("Fault Prob:", res_with_ctx.get("fault_probability"))
print("Predicted Category:", res_with_ctx.get("predicted_fault_category"))
print("Multiclass Confidence:", res_with_ctx.get("multiclass_confidence"))
print("Abnormal Sensors:", [s["sensor_name"] for s in res_with_ctx.get("sensor_diagnostics", {}).get("abnormal_sensors", [])])
print("Range Warnings:", res_with_ctx.get("range_warnings"))

