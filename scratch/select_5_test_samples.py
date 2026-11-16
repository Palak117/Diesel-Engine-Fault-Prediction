import pandas as pd
import json
import urllib.request

prepared_df = pd.read_parquet('data/processed/engine_data_prepared_v2.parquet')
raw_df = pd.read_parquet('data/main_df_standardized.parquet')

# 17 target features requested by user
FEATURES_ORDER = [
    'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
    'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
    'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx'
]

# Pick 5 representative indices inside test split:
# Recording 1: Healthy (test range 3200-4000)
# Recording 7: Healthy (test range 332622-345716)
# Recording 8: EGVClog_20 (test range 398093-411187)
# Recording 3: MAFLowDrift_80 (test range 70738-83832)
# Recording 5: MAPLowDrift_70 (test range 201680-214774)

candidate_rows = [
    {"target_label": "Healthy", "row_idx": 3500, "rec_id": 1, "desc": "Healthy Sample 1 (Steady Operating Point)"},
    {"target_label": "Healthy", "row_idx": 335000, "rec_id": 7, "desc": "Healthy Sample 2 (Dynamic RDE Cycle)"},
    {"target_label": "EGVClog", "row_idx": 402000, "rec_id": 8, "desc": "Faulty Sample 1 (EGR Valve Clog 20%)"},
    {"target_label": "MAFLowDrift", "row_idx": 74000, "rec_id": 3, "desc": "Faulty Sample 2 (MAF Low Drift 80%)"},
    {"target_label": "MAPLowDrift", "row_idx": 206000, "rec_id": 5, "desc": "Faulty Sample 3 (MAP Low Drift 70%)"}
]

extracted_samples = []

for item in candidate_rows:
    idx = item["row_idx"]
    row_prep = prepared_df.iloc[idx]
    row_raw = raw_df.iloc[idx]
    
    # Assert row is strictly in test split
    assert row_prep["split"] == "test", f"Row {idx} is NOT in test split!"
    
    # Assert values in prepared match raw within float32 tolerance
    for feat in FEATURES_ORDER:
        val_prep = float(row_prep[feat])
        val_raw = float(row_raw[feat])
        assert abs(val_prep - val_raw) < 1e-4, f"Mismatch on {feat} at row {idx}"
        
    actual_fault_type = str(row_prep["fault_type"])
    actual_drive_cycle = str(row_prep["drive_cycle"])
    actual_binary = "Healthy" if actual_fault_type == "Healthy" else "Faulty"
    
    # Query deployed model to confirm prediction
    reading_dict = {feat: float(row_raw[feat]) for feat in FEATURES_ORDER}
    req_payload = {
        "engine_id": "ENG-AUDIT-SAMPLE",
        "input_mode": "standardized_zscore",
        "reading": reading_dict,
        "use_history_context": False,
        "save_to_history": False
    }
    
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8000/api/v1/predict",
            data=json.dumps(req_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req) as resp:
            pred_res = json.loads(resp.read().decode())
            pred_cond = pred_res.get("condition")
            pred_prob = pred_res.get("fault_probability")
            pred_cat = pred_res.get("predicted_fault_category")
            pred_prio = pred_res.get("priority")
            diag_abn = [s["sensor_name"] for s in pred_res.get("sensor_diagnostics", {}).get("abnormal_sensors", [])]
    except Exception as e:
        pred_cond = f"API Error: {e}"
        pred_prob = None
        pred_cat = None
        pred_prio = None
        diag_abn = []

    sample_info = {
        "dataset_row_index": idx,
        "recording_id": int(row_prep["recording_id"]),
        "split": str(row_prep["split"]),
        "drive_cycle": actual_drive_cycle,
        "ground_truth_binary": actual_binary,
        "ground_truth_fault_category": actual_fault_type,
        "description": item["desc"],
        "signals": reading_dict,
        "deployed_model_prediction": {
            "condition": pred_cond,
            "fault_probability": pred_prob,
            "predicted_category": pred_cat,
            "priority": pred_prio,
            "abnormal_sensors": diag_abn
        }
    }
    extracted_samples.append(sample_info)

with open("scratch/5_test_samples.json", "w") as f:
    json.dump(extracted_samples, f, indent=2)

print("Extraction completed successfully!")
for s in extracted_samples:
    print(f"Row {s['dataset_row_index']} | GT: {s['ground_truth_fault_category']} | Model Pred: {s['deployed_model_prediction']['condition']} ({s['deployed_model_prediction']['predicted_category']})")
