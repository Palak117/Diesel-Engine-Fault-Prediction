import pandas as pd, joblib, sys
sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from backend.services.sensor_diagnostics import compute_baselines_for_latest_row
pipe = joblib.load('models/fault_classification/autoguard_binary_classifier_v2.joblib')
df = pd.read_parquet('data/main_df_standardized.parquet')
healthy_rows = df[df['fault_type'] == 'Healthy'].iloc[5000:5025].copy()
b = compute_baselines_for_latest_row(pipe.residual_transformer, healthy_rows)
print("Genuine Healthy rows 5000:5025 residuals:")
for s, data in b.items():
    print(f"  {s:20s}: xs_z={data['xs_res_z']:+.2f}, op_z={data['op_res_z']:+.2f}")

