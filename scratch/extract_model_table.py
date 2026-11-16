import pandas as pd
import json

b = pd.read_csv('artifacts/validation_binary_benchmark_v2.csv')
b_comb = b[(b['feature_view'] == 'combined166') & (b['protocol'] == 'chronological_inner')]
print('=== BINARY CANDIDATES (combined166, chronological_inner) ===')
for _, r in b_comb.iterrows():
    print(f"{r['model']}: Acc={r['val_accuracy']:.4f}, BalAcc={r['balanced_accuracy']:.4f}, Prec={r['fault_precision']:.4f}, Rec={r['fault_recall']:.4f}, F1={r['fault_f1']:.4f}, ROC_AUC={r['roc_auc']:.4f}, PR_AUC={r['pr_auc']:.4f}, FitTime={r['fit_sec']:.2f}s")

m = pd.read_csv('artifacts/validation_multiclass_benchmark_v2.csv')
m_comb = m[(m['feature_view'] == 'combined166') & (m['protocol'] == 'chronological_inner')]
print('\n=== MULTICLASS CANDIDATES (combined166, chronological_inner) ===')
for _, r in m_comb.iterrows():
    print(f"{r['model']}: Acc={r['val_accuracy']:.4f}, BalAcc={r['balanced_accuracy']:.4f}, MacroPrec={r['macro_precision']:.4f}, MacroRec={r['macro_recall']:.4f}, MacroF1={r['macro_f1']:.4f}, FitTime={r['fit_sec']:.2f}s")

print('\n=== FINAL PRODUCTION MODELS ===')
with open('artifacts/binary_fault_report_v2.json') as fp:
    bf = json.load(fp)
    print("Final Binary V2:", bf)

with open('artifacts/fault_classification_metrics_v2.json') as fp:
    mf = json.load(fp)
    print("\nFinal Multiclass V2:", mf)

with open('artifacts/sensor_forecasting_metrics_v2.json') as fp:
    ff = json.load(fp)
    print("\nForecaster V2 horizons:", {h: {"R2": ff['horizons'][h]['test_mean_r2'], "MAE": ff['horizons'][h]['test_mean_mae'], "RMSE": ff['horizons'][h]['test_mean_rmse'], "FitTime": ff['horizons'][h]['fit_time_sec']} for h in ff['horizons']})
