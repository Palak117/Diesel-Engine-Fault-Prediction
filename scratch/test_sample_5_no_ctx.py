import urllib.request
import json

sample_5 = {
  "EngRPM": 0.614563,
  "EngTq": 0.207822,
  "TempEGR": 0.80116,
  "TempCoEGR": 1.015724,
  "PrsEGR": 1.45849,
  "EGR_position_desired": 22.90812,
  "MAF": -0.28041,
  "MAP": -0.374711,
  "HPCInPrs": 0.441529,
  "HPCOutTemp": 0.710588,
  "CACOutTemp": 0.630513,
  "InTemp": 1.449543,
  "InThrPos": -1.678229,
  "ExTemp": 0.620026,
  "LPTOutTemp": 0.543778,
  "O2concEx": -0.776615,
  "NOxconcEx": -0.357468
}

req_no_ctx = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/predict",
    data=json.dumps({
        "engine_id": "ENG-CLEAN-TEST-5",
        "input_mode": "standardized_zscore",
        "reading": sample_5,
        "use_history_context": False,
        "save_to_history": False
    }).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_no_ctx = json.loads(urllib.request.urlopen(req_no_ctx).read().decode())

print("=== SAMPLE 5 (MAPLowDrift_70) WITHOUT HISTORY CONTEXT ===")
print("Condition:", res_no_ctx.get("condition"))
print("Fault Prob:", res_no_ctx.get("fault_probability"))
print("Predicted Category:", res_no_ctx.get("predicted_fault_category"))
print("Multiclass Confidence:", res_no_ctx.get("multiclass_confidence"))
print("Maintenance Suspected:", res_no_ctx.get("maintenance", {}).get("suspected_fault"))

