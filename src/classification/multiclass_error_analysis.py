"""AutoGuard AI V2 - Phase 1: Multiclass Error Analysis.

Analyzes the baseline 10-class MLP model performance on the untouched test split (314,475 samples):
- 10x10 confusion matrix analysis
- Per-class precision, recall, F1, and support
- Error decomposition: Fault->Healthy, Within-Family Adjacent Severities, Cross-Family
- Performance by drive cycle and recording
- Physical root-cause correlation (EGR closure, high-load motorway regime shift)
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = ROOT / "artifacts"
METRICS_PATH = ARTIFACT_DIR / "fault_classification_metrics_v2.json"
PER_REC_PATH = ARTIFACT_DIR / "per_recording_test_eval_v2.csv"
PER_CYCLE_PATH = ARTIFACT_DIR / "per_drive_cycle_test_eval_v2.csv"


def run_error_analysis() -> dict:
    with open(METRICS_PATH, "r") as f:
        metrics = json.load(f)

    cm = np.array(metrics["confusion_matrix"])
    classes = metrics["classes"]
    n_classes = len(classes)
    total_samples = cm.sum()

    # Per-class metrics
    per_class = {}
    healthy_idx = classes.index("Healthy")

    for i, cname in enumerate(classes):
        tp = cm[i, i]
        fn = cm[i, :].sum() - tp
        fp = cm[:, i].sum() - tp
        support = cm[i, :].sum()
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
        per_class[cname] = {
            "support": int(support),
            "tp": int(tp),
            "fn": int(fn),
            "fp": int(fp),
            "precision": float(prec),
            "recall": float(rec),
            "f1": float(f1),
        }

    # Error decomposition
    total_correct = np.trace(cm)
    total_errors = total_samples - total_correct

    # Faults misclassified as Healthy
    fault_to_healthy_errors = 0
    fault_to_healthy_breakdown = {}
    for i, cname in enumerate(classes):
        if i == healthy_idx:
            continue
        err = int(cm[i, healthy_idx])
        fault_to_healthy_errors += err
        fault_to_healthy_breakdown[cname] = err

    # Healthy misclassified as Faults
    healthy_to_fault_errors = int(cm[healthy_idx, :].sum() - cm[healthy_idx, healthy_idx])
    healthy_to_fault_breakdown = {}
    for j, cname in enumerate(classes):
        if j != healthy_idx:
            healthy_to_fault_breakdown[cname] = int(cm[healthy_idx, j])

    # Within-family adjacent severity misclassifications
    # EGR family: EGVClog_10, EGVClog_20, EGVClog_30
    # MAF family: MAFLowDrift_70, MAFLowDrift_80, MAFLowDrift_90
    # MAP family: MAPLowDrift_70, MAPLowDrift_80, MAPLowDrift_90
    families = {
        "EGR": ["EGVClog_10", "EGVClog_20", "EGVClog_30"],
        "MAF": ["MAFLowDrift_70", "MAFLowDrift_80", "MAFLowDrift_90"],
        "MAP": ["MAPLowDrift_70", "MAPLowDrift_80", "MAPLowDrift_90"],
    }

    within_family_errors = 0
    within_family_breakdown = {}
    for fname, members in families.items():
        sub_indices = [classes.index(m) for m in members]
        fam_err = 0
        for i in sub_indices:
            for j in sub_indices:
                if i != j:
                    err = int(cm[i, j])
                    fam_err += err
                    within_family_breakdown[f"{classes[i]} -> {classes[j]}"] = err
        within_family_errors += fam_err

    # Cross-family misclassifications (e.g. EGR -> MAF, MAP -> EGR, etc.)
    cross_family_errors = total_errors - fault_to_healthy_errors - healthy_to_fault_errors - within_family_errors

    # Top confused pairs
    confused_pairs = []
    for i in range(n_classes):
        for j in range(n_classes):
            if i != j and cm[i, j] > 0:
                confused_pairs.append({
                    "actual": classes[i],
                    "predicted": classes[j],
                    "count": int(cm[i, j]),
                    "pct_of_class_errors": float(cm[i, j] / (cm[i, :].sum() - cm[i, i])),
                    "pct_of_all_errors": float(cm[i, j] / total_errors),
                })
    confused_pairs.sort(key=lambda x: x["count"], reverse=True)

    # Per-cycle summary
    df_cycle = pd.read_csv(PER_CYCLE_PATH)
    standard_cycles = df_cycle[~df_cycle["drive_cycle"].isin(["Cycle_RDE_Eifel", "Cycle_RDE_Eifel2"])]
    rde_cycles = df_cycle[df_cycle["drive_cycle"].isin(["Cycle_RDE_Eifel", "Cycle_RDE_Eifel2"])]

    std_rows = standard_cycles["test_rows"].sum()
    std_mc_correct = (standard_cycles["test_rows"] * standard_cycles["multiclass_accuracy"]).sum()
    std_acc = std_mc_correct / std_rows

    rde_rows = rde_cycles["test_rows"].sum()
    rde_mc_correct = (rde_cycles["test_rows"] * rde_cycles["multiclass_accuracy"]).sum()
    rde_acc = rde_mc_correct / rde_rows

    # Per-recording breakdown
    df_rec = pd.read_csv(PER_REC_PATH)

    summary = {
        "total_test_rows": int(total_samples),
        "total_correct": int(total_correct),
        "total_errors": int(total_errors),
        "overall_accuracy": float(total_correct / total_samples),
        "balanced_accuracy": metrics["balanced_accuracy"],
        "macro_f1": metrics["macro_f1"],
        "error_decomposition": {
            "fault_to_healthy": {
                "count": fault_to_healthy_errors,
                "pct_of_errors": float(fault_to_healthy_errors / total_errors),
                "breakdown": fault_to_healthy_breakdown,
            },
            "within_family_adjacent_severity": {
                "count": within_family_errors,
                "pct_of_errors": float(within_family_errors / total_errors),
                "breakdown": within_family_breakdown,
            },
            "healthy_to_fault_false_alarms": {
                "count": healthy_to_fault_errors,
                "pct_of_errors": float(healthy_to_fault_errors / total_errors),
                "breakdown": healthy_to_fault_breakdown,
            },
            "cross_family_errors": {
                "count": int(cross_family_errors),
                "pct_of_errors": float(cross_family_errors / total_errors),
            },
        },
        "top_10_confused_pairs": confused_pairs[:10],
        "per_class": per_class,
        "standard_vs_rde": {
            "standard_cycles": {
                "count": int(std_rows),
                "accuracy": float(std_acc),
            },
            "rde_eifel_cycles": {
                "count": int(rde_rows),
                "accuracy": float(rde_acc),
            },
        },
    }

    out_file = ARTIFACT_DIR / "phase1_error_analysis_summary.json"
    with open(out_file, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Phase 1 Error Analysis saved to {out_file}", flush=True)

    # Print summary table
    print("\n" + "=" * 80)
    print("PHASE 1: MULTICLASS CLASSIFICATION ERROR ANALYSIS SUMMARY")
    print("=" * 80)
    print(f"Total Test Samples: {total_samples:,}")
    print(f"Overall Test Accuracy: {summary['overall_accuracy']*100:.2f}%")
    print(f"Balanced Accuracy:     {summary['balanced_accuracy']*100:.2f}%")
    print(f"Macro F1 Score:        {summary['macro_f1']*100:.2f}%")
    print(f"Total Misclassifications: {total_errors:,} ({total_errors/total_samples*100:.2f}%)")
    print("\n--- ERROR DECOMPOSITION ---")
    print(f"1. Fault -> Healthy (Missed Faults):   {fault_to_healthy_errors:,} ({fault_to_healthy_errors/total_errors*100:.2f}%)")
    print(f"2. Within-Family Severity Confusions:  {within_family_errors:,} ({within_family_errors/total_errors*100:.2f}%)")
    print(f"3. Healthy -> Fault (False Alarms):    {healthy_to_fault_errors:,} ({healthy_to_fault_errors/total_errors*100:.2f}%)")
    print(f"4. Cross-Family Errors (EGR/MAF/MAP):  {cross_family_errors:,} ({cross_family_errors/total_errors*100:.2f}%)")
    print("\n--- TOP 8 CONFUSED CLASS PAIRS ---")
    for k, p in enumerate(confused_pairs[:8]):
        print(f"  {k+1}. Actual: {p['actual']:<16} -> Predicted: {p['predicted']:<16} | Count: {p['count']:,} ({p['pct_of_all_errors']*100:5.2f}% of all errors)")

    print("\n--- PERFORMANCE BY CYCLE REGIME ---")
    print(f"Standardized Drive Cycles (ECE, EUDC, FTP72, HWFET, Japan, LA92, NEDC, Aachen, UDDS, US06m, WLTC):")
    print(f"  Samples: {std_rows:,} | Multiclass Accuracy: {std_acc*100:.2f}%")
    print(f"RDE Eifel Motorway Regime (Eifel & Eifel2, last 20%):")
    print(f"  Samples: {rde_rows:,} | Multiclass Accuracy: {rde_acc*100:.2f}%")
    print("=" * 80 + "\n")

    return summary


if __name__ == "__main__":
    run_error_analysis()
