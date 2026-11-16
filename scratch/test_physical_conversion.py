import sys
from pathlib import Path
import numpy as np

ROOT = Path(".").resolve()
sys.path.insert(0, str(ROOT))

from backend.services.model_service import ModelService

ml = ModelService()
ml.load()

DIESEL_PHYSICAL_CALIBRATION = {
    "EngRPM": {"mean": 2000.0, "std": 650.0},
    "EngTq": {"mean": 180.0, "std": 95.0},
    "InThrPos": {"mean": 85.0, "std": 15.0},
    "EGR_position_desired": {"mean": 0.0, "std": 1.0},
    "MAF": {"mean": 48.0, "std": 26.0},
    "MAP": {"mean": 165.0, "std": 42.0},
    "PrsEGR": {"mean": 175.0, "std": 45.0},
    "TempEGR": {"mean": 280.0, "std": 85.0},
    "TempCoEGR": {"mean": 95.0, "std": 30.0},
    "HPCInPrs": {"mean": 98.0, "std": 2.5},
    "HPCOutTemp": {"mean": 110.0, "std": 35.0},
    "CACOutTemp": {"mean": 42.0, "std": 12.0},
    "InTemp": {"mean": 45.0, "std": 14.0},
    "ExTemp": {"mean": 420.0, "std": 110.0},
    "LPTOutTemp": {"mean": 300.0, "std": 80.0},
    "O2concEx": {"mean": 8.5, "std": 3.2},
    "NOxconcEx": {"mean": 320.0, "std": 140.0},
}

case1_physical = {
    "EngRPM": 2100.0,
    "EngTq": 220.0,
    "TempEGR": 290.0,
    "TempCoEGR": 95.0,
    "PrsEGR": 185.0,
    "EGR_position_desired": 28.0,
    "MAF": 52.0,
    "MAP": 175.0,
    "HPCInPrs": 97.5,
    "HPCOutTemp": 115.0,
    "CACOutTemp": 44.0,
    "InTemp": 46.0,
    "InThrPos": 88.0,
    "ExTemp": 440.0,
    "LPTOutTemp": 310.0,
    "O2concEx": 8.2,
    "NOxconcEx": 340.0,
}

# Convert case 1
z_case1 = {}
for k, v in case1_physical.items():
    if k == "EGR_position_desired":
        z_case1[k] = float(np.clip(v, 0.0, 75.0))
    else:
        c = DIESEL_PHYSICAL_CALIBRATION[k]
        z_case1[k] = float((v - c["mean"]) / c["std"])

print("--- Converted Z-Scores for Case 1 ---")
for k, z in z_case1.items():
    print(f"{k:<20}: phys={case1_physical[k]} -> z={z:+.3f}")

pred1 = ml.predict_with_context(context_rows=[], latest_signals=z_case1)
print("\n--- Model Prediction on Case 1 ---")
print("Condition:", pred1["condition"])
print("Fault Probability:", f"{pred1['fault_probability']*100:.1f}%")
print("Predicted Fault:", pred1["predicted_fault_category"], f"({pred1['multiclass_confidence']*100:.1f}%)")
print("Residual L2:", f"{pred1['health_residual_norm']:.4f}")
print("Priority:", pred1["priority"])
print("Component health type:", type(pred1["component_health"]))
print("Component health:", pred1["component_health"])
