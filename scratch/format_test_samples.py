import json

data = json.load(open('scratch/5_test_samples.json'))

FEATURES_ORDER = [
    'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
    'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
    'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx'
]

out_lines = []

for i, s in enumerate(data, 1):
    out_lines.append(f"### Sample {i}: {s['description']}")
    out_lines.append(f"- **Source Dataset Row Index:** `main_df_standardized.parquet` row #{s['dataset_row_index']}")
    out_lines.append(f"- **Dataset Split:** `split == 'test'` (Recording #{s['recording_id']}, `{s['drive_cycle']}`)")
    out_lines.append(f"- **Ground-Truth Label:** **{s['ground_truth_binary']}** (`{s['ground_truth_fault_category']}`)")
    out_lines.append(f"- **Deployed Model Prediction:** `{s['deployed_model_prediction']['condition']}` (Category: `{s['deployed_model_prediction']['predicted_category']}`, Fault Prob: `{s['deployed_model_prediction']['fault_probability']:.4f}`, Priority: `{s['deployed_model_prediction']['priority']}`)")
    out_lines.append("")
    out_lines.append("| Feature | Value (Standardized z-score) |")
    out_lines.append("| :--- | :---: |")
    for feat in FEATURES_ORDER:
        val = s['signals'][feat]
        out_lines.append(f"| `{feat}` | **{val:.6f}** |")
    out_lines.append("")
    out_lines.append("```json")
    json_reading = {k: round(s['signals'][k], 6) for k in FEATURES_ORDER}
    out_lines.append(json.dumps(json_reading, indent=2))
    out_lines.append("```")
    out_lines.append("\n---\n")

print("\n".join(out_lines))
with open("scratch/formatted_5_samples.md", "w") as f:
    f.write("\n".join(out_lines))

