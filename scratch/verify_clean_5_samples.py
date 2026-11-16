import urllib.request
import json

samples = [
    {
        "name": "Sample 1 (Ground Truth: Healthy)",
        "reading": {
            "EngRPM": 1.546771, "EngTq": -0.86604, "TempEGR": 0.123744, "TempCoEGR": 1.1958,
            "PrsEGR": -0.513986, "EGR_position_desired": 35.50716, "MAF": -1.126005, "MAP": -0.640422,
            "HPCInPrs": -0.387859, "HPCOutTemp": 0.874329, "CACOutTemp": 0.782891, "InTemp": 1.801885,
            "InThrPos": 0.965097, "ExTemp": -0.362193, "LPTOutTemp": 1.114783, "O2concEx": 0.735191,
            "NOxconcEx": -0.572789
        },
        "gt": "Healthy"
    },
    {
        "name": "Sample 2 (Ground Truth: Healthy)",
        "reading": {
            "EngRPM": 2.009534, "EngTq": 2.730271, "TempEGR": 1.395743, "TempCoEGR": 0.441126,
            "PrsEGR": 3.372063, "EGR_position_desired": 5.170497, "MAF": 3.519803, "MAP": 2.368134,
            "HPCInPrs": 2.238811, "HPCOutTemp": 1.669107, "CACOutTemp": 1.382572, "InTemp": 0.013134,
            "InThrPos": -1.824658, "ExTemp": 2.371029, "LPTOutTemp": 1.133992, "O2concEx": -0.955198,
            "NOxconcEx": 3.777462
        },
        "gt": "Healthy"
    },
    {
        "name": "Sample 3 (Ground Truth: EGVClog_20)",
        "reading": {
            "EngRPM": 0.69061, "EngTq": 0.501432, "TempEGR": 0.446566, "TempCoEGR": -0.136336,
            "PrsEGR": 0.141992, "EGR_position_desired": 74.99999, "MAF": 0.470612, "MAP": 0.257755,
            "HPCInPrs": 0.178845, "HPCOutTemp": 0.3132, "CACOutTemp": 0.389658, "InTemp": -0.239532,
            "InThrPos": -1.361128, "ExTemp": 0.547708, "LPTOutTemp": 0.688873, "O2concEx": -0.345853,
            "NOxconcEx": 0.592729
        },
        "gt": "EGVClog_20"
    },
    {
        "name": "Sample 4 (Ground Truth: MAFLowDrift_80)",
        "reading": {
            "EngRPM": 0.747153, "EngTq": -0.150168, "TempEGR": 0.002979, "TempCoEGR": 0.031926,
            "PrsEGR": 0.100864, "EGR_position_desired": 27.31102, "MAF": -0.90914, "MAP": -0.083754,
            "HPCInPrs": -0.104095, "HPCOutTemp": -0.189987, "CACOutTemp": 0.148803, "InTemp": 0.240302,
            "InThrPos": 0.497465, "ExTemp": -0.095686, "LPTOutTemp": 0.046293, "O2concEx": -0.220956,
            "NOxconcEx": -0.392289
        },
        "gt": "MAFLowDrift_80"
    },
    {
        "name": "Sample 5 (Ground Truth: MAPLowDrift_70)",
        "reading": {
            "EngRPM": 0.614563, "EngTq": 0.207822, "TempEGR": 0.80116, "TempCoEGR": 1.015724,
            "PrsEGR": 1.45849, "EGR_position_desired": 22.90812, "MAF": -0.28041, "MAP": -0.374711,
            "HPCInPrs": 0.441529, "HPCOutTemp": 0.710588, "CACOutTemp": 0.630513, "InTemp": 1.449543,
            "InThrPos": -1.678229, "ExTemp": 0.620026, "LPTOutTemp": 0.543778, "O2concEx": -0.776615,
            "NOxconcEx": -0.357468
        },
        "gt": "MAPLowDrift_70"
    }
]

print("================================================================================")
print("VERIFYING ALL 5 SAMPLES WITH use_history_context = False (ISOLATED SNAPSHOT)")
print("================================================================================")
for s in samples:
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/predict",
        data=json.dumps({
            "engine_id": "ENG-CLEAN-BENCHMARK",
            "input_mode": "standardized_zscore",
            "reading": s["reading"],
            "use_history_context": False,
            "save_to_history": False
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    res = json.loads(urllib.request.urlopen(req).read().decode())
    cond = res.get("condition")
    prob = res.get("fault_probability")
    cat = res.get("predicted_fault_category")
    mc_conf = res.get("multiclass_confidence")
    abn = [x["sensor_name"] for x in res.get("sensor_diagnostics", {}).get("abnormal_sensors", [])]
    watch = [x["sensor_name"] for x in res.get("sensor_diagnostics", {}).get("watch_sensors", [])]
    maint_sus = res.get("maintenance", {}).get("suspected_fault")
    
    print(f"\n{s['name']}")
    print(f"  Ground Truth:           {s['gt']}")
    print(f"  Predicted Condition:    {cond} (Fault Prob: {prob*100:.1f}%)")
    print(f"  Predicted Category:     {cat} (Confidence: {mc_conf*100:.1f}%)")
    print(f"  Abnormal Sensors ({len(abn)}):  {abn}")
    print(f"  Watch Sensors ({len(watch)}):     {watch}")
    print(f"  Maintenance Suspected:  {maint_sus}")

