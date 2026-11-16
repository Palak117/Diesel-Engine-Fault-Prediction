"""AutoGuard AI - Version 2 Final Training, Untouched Test Evaluation & Model Saving.

Preserves all original datasets, scripts, reports, and v1 models untouched.
Uses validation-selected architectures (`MLP_bin_balanced` and `MLP_mc_direct`
with `combined166`: 102 causal features + 64 Healthy-only physics residuals).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from classification.pipeline_v2 import AutoGuardPredictorV2
from preprocessing.feature_engineering_v2 import SIGNALS
from preprocessing.physics_residuals_v2 import PhysicsResidualTransformer

DATA_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"
MODEL_DIR = ROOT / "models" / "fault_classification"
ARTIFACT_DIR = ROOT / "artifacts"

GROUP1_HEALTHY_CYCLES = [
    "Cycle_RDE_Aachen", "Cycle_WLTC", "Cycle_LA92DDS",
    "Cycle_HWFET", "Cycle_EUDC", "Cycle_Japan11", "Cycle_FTP72",
]
GROUP2_HEALTHY_CYCLES = [
    "Cycle_RDE_Aachen_inv", "Cycle_US06m", "Cycle_UDDS",
    "Cycle_NEDC", "Cycle_Japan1015", "Cycle_ECE",
]


def get_causal_cols(df: pd.DataFrame) -> list[str]:
    meta = {"flag", "drive_cycle", "recording_id", "split", "fault_type", "binary_target"}
    return [c for c in df.columns if c not in meta]


def balanced_binary_indices(y_mc_str: np.ndarray, y_bin: np.ndarray, seed: int = 42) -> np.ndarray:
    """Use ALL Healthy training rows + equal count of Faulty rows stratified across 9 fault classes."""
    rng = np.random.default_rng(seed)
    healthy_idx = np.where(y_bin == 0)[0]
    n_healthy = len(healthy_idx)
    fault_classes = sorted([c for c in np.unique(y_mc_str) if c != "Healthy"])
    per_fault = n_healthy // len(fault_classes)

    parts = [healthy_idx]
    for fc in fault_classes:
        fc_idx = np.where(y_mc_str == fc)[0]
        chosen = rng.choice(fc_idx, size=min(per_fault, len(fc_idx)), replace=False)
        parts.append(chosen)

    out = np.concatenate(parts)
    rng.shuffle(out)
    return out


def tune_threshold_on_inner_val(train_df: pd.DataFrame, causal_cols: list[str]) -> float:
    """Select binary probability threshold strictly on chronological inner validation (0-60% -> 60-80%)."""
    is_tr = np.zeros(len(train_df), dtype=bool)
    is_va = np.zeros(len(train_df), dtype=bool)
    for _, idx in train_df.groupby("recording_id", sort=False).groups.items():
        pos = np.asarray(idx)
        cut = int(len(pos) * 0.75)
        is_tr[pos[:cut]] = True
        is_va[pos[cut:]] = True

    tr_sub = train_df.loc[is_tr].reset_index(drop=True)
    va_sub = train_df.loc[is_va].reset_index(drop=True)

    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
    res_tf.fit(tr_sub, tr_sub["fault_type"].to_numpy())
    X_tr_all = np.hstack([tr_sub[causal_cols].to_numpy(np.float32), res_tf.transform(tr_sub).to_numpy(np.float32)])
    X_va_all = np.hstack([va_sub[causal_cols].to_numpy(np.float32), res_tf.transform(va_sub).to_numpy(np.float32)])

    b_idx = balanced_binary_indices(tr_sub["fault_type"].to_numpy(), tr_sub["binary_target"].to_numpy(np.int8))
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr_all[b_idx])
    X_va_s = scaler.transform(X_va_all)

    mlp = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=60,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp.fit(X_tr_s, tr_sub["binary_target"].to_numpy(np.int8)[b_idx])
    probs = mlp.predict_proba(X_va_s)[:, 1]
    y_va = va_sub["binary_target"].to_numpy(np.int8)

    best_thr = 0.50
    best_score = -1.0
    print("\n[Validation Threshold Sweep on chronological_inner (60-80%)]", flush=True)
    for thr in [0.35, 0.40, 0.45, 0.50, 0.55]:
        pred = (probs >= thr).astype(np.int8)
        acc = accuracy_score(y_va, pred)
        bal = balanced_accuracy_score(y_va, pred)
        prec = precision_score(y_va, pred, zero_division=0)
        rec = recall_score(y_va, pred, zero_division=0)
        f1 = f1_score(y_va, pred, zero_division=0)
        print(f"  thr={thr:.2f} -> acc={acc*100:5.2f}% bal={bal*100:5.2f}% prec={prec*100:5.2f}% rec={rec*100:5.2f}% f1={f1*100:5.2f}%", flush=True)
        # Select threshold maximizing (acc + bal)/2 subject to precision >= 0.96
        score = 0.5 * (acc + bal)
        if prec >= 0.96 and score > best_score:
            best_score = score
            best_thr = thr
    print(f"Selected binary threshold from validation: {best_thr:.2f}", flush=True)
    return best_thr


def run_full_cycle_cross_eval(df: pd.DataFrame, causal_cols: list[str], encoder: LabelEncoder, bin_thr: float) -> dict:
    """Secondary generalization check: train on 0-100% of one RDE cycle + half Healthy cycles, test on the other."""
    cyc = df["drive_cycle"].to_numpy()
    folds = [
        (
            "Full_Eifel->Eifel2",
            (cyc == "Cycle_RDE_Eifel") | np.isin(cyc, GROUP1_HEALTHY_CYCLES),
            (cyc == "Cycle_RDE_Eifel2") | np.isin(cyc, GROUP2_HEALTHY_CYCLES),
        ),
        (
            "Full_Eifel2->Eifel",
            (cyc == "Cycle_RDE_Eifel2") | np.isin(cyc, GROUP2_HEALTHY_CYCLES),
            (cyc == "Cycle_RDE_Eifel") | np.isin(cyc, GROUP1_HEALTHY_CYCLES),
        ),
    ]
    summary = {}
    for fname, tr_m, va_m in folds:
        tr_df = df.loc[tr_m].reset_index(drop=True)
        te_df = df.loc[va_m].reset_index(drop=True)
        res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
        res_tf.fit(tr_df, tr_df["fault_type"].to_numpy())
        X_tr = np.hstack([tr_df[causal_cols].to_numpy(np.float32), res_tf.transform(tr_df).to_numpy(np.float32)])
        X_te = np.hstack([te_df[causal_cols].to_numpy(np.float32), res_tf.transform(te_df).to_numpy(np.float32)])

        # Binary balanced MLP
        b_idx = balanced_binary_indices(tr_df["fault_type"].to_numpy(), tr_df["binary_target"].to_numpy(np.int8))
        sc_b = StandardScaler()
        mlp_b = MLPClassifier(hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=50,
                              early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42)
        mlp_b.fit(sc_b.fit_transform(X_tr[b_idx]), tr_df["binary_target"].to_numpy(np.int8)[b_idx])
        p_b = mlp_b.predict_proba(sc_b.transform(X_te))[:, 1]
        pred_b = (p_b >= bin_thr).astype(np.int8)
        y_te_b = te_df["binary_target"].to_numpy(np.int8)

        # Multiclass MLP (stratified 400k for fast full-cycle refit)
        sss = StratifiedShuffleSplit(n_splits=1, train_size=min(400_000, len(X_tr)), random_state=42)
        m_idx, _ = next(sss.split(np.zeros(len(X_tr)), tr_df["fault_type"].to_numpy()))
        sc_m = StandardScaler()
        y_tr_m = encoder.transform(tr_df["fault_type"].to_numpy())
        y_te_m = encoder.transform(te_df["fault_type"].to_numpy())
        mlp_m = MLPClassifier(hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=50,
                              early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42)
        mlp_m.fit(sc_m.fit_transform(X_tr[m_idx]), y_tr_m[m_idx])
        pred_m = mlp_m.predict(sc_m.transform(X_te))

        summary[fname] = {
            "binary_accuracy": float(accuracy_score(y_te_b, pred_b)),
            "binary_balanced_accuracy": float(balanced_accuracy_score(y_te_b, pred_b)),
            "binary_fault_precision": float(precision_score(y_te_b, pred_b, zero_division=0)),
            "binary_fault_recall": float(recall_score(y_te_b, pred_b, zero_division=0)),
            "binary_fault_f1": float(f1_score(y_te_b, pred_b, zero_division=0)),
            "binary_roc_auc": float(roc_auc_score(y_te_b, p_b)),
            "multiclass_accuracy": float(accuracy_score(y_te_m, pred_m)),
            "multiclass_balanced_accuracy": float(balanced_accuracy_score(y_te_m, pred_m)),
            "multiclass_macro_f1": float(f1_score(y_te_m, pred_m, average="macro", zero_division=0)),
        }
        print(f"\n[Full-Cycle Cross-Cycle Refit: {fname}]", flush=True)
        print(f"  Binary:     acc={summary[fname]['binary_accuracy']*100:5.2f}% bal={summary[fname]['binary_balanced_accuracy']*100:5.2f}% "
              f"prec={summary[fname]['binary_fault_precision']*100:5.2f}% rec={summary[fname]['binary_fault_recall']*100:5.2f}% auc={summary[fname]['binary_roc_auc']:.4f}", flush=True)
        print(f"  Multiclass: acc={summary[fname]['multiclass_accuracy']*100:5.2f}% bal={summary[fname]['multiclass_balanced_accuracy']*100:5.2f}% "
              f"macroF1={summary[fname]['multiclass_macro_f1']*100:5.2f}%", flush=True)
    return summary


def main() -> None:
    print("=" * 75, flush=True)
    print("AUTOGUARD AI V2 - FINAL TRAINING & UNTOUCHED TEST EVALUATION", flush=True)
    print("=" * 75, flush=True)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(DATA_PATH)
    causal_cols = get_causal_cols(df)

    train_df = df[df["split"] == "train"].reset_index(drop=True)
    test_df = df[df["split"] == "test"].reset_index(drop=True)

    encoder = LabelEncoder()
    encoder.fit(train_df["fault_type"])

    # Compute training-only feature range bounds for out-of-range warnings
    train_bounds = {
        col: (float(train_df[col].min()), float(train_df[col].max()))
        for col in SIGNALS
    }

    # Step 1: Select binary threshold strictly on validation inside train
    best_bin_thr = tune_threshold_on_inner_val(train_df, causal_cols)

    # Step 2: Fit PhysicsResidualTransformer strictly on full train Healthy rows
    t0 = time.time()
    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=300_000)
    res_tf.fit(train_df, train_df["fault_type"].to_numpy())
    res_tr = res_tf.transform(train_df)
    res_te = res_tf.transform(test_df)
    res_cols = list(res_tr.columns)
    all_feature_names = causal_cols + res_cols
    print(f"\nFitted final PhysicsResidualTransformer on train Healthy rows in {time.time()-t0:.2f}s (total features={len(all_feature_names)})", flush=True)

    X_train_full = np.hstack([train_df[causal_cols].to_numpy(np.float32), res_tr.to_numpy(np.float32)])
    X_test_full = np.hstack([test_df[causal_cols].to_numpy(np.float32), res_te.to_numpy(np.float32)])

    y_train_bin = train_df["binary_target"].to_numpy(np.int8)
    y_test_bin = test_df["binary_target"].to_numpy(np.int8)
    y_train_mc = encoder.transform(train_df["fault_type"].to_numpy())
    y_test_mc = encoder.transform(test_df["fault_type"].to_numpy())

    # ------------------------------------------------------------------
    # Step 3: Train Final Binary Classifier V2 (Class-Balanced MLP)
    # ------------------------------------------------------------------
    print("\nTraining final Binary MLPClassifier V2 on balanced full train...", flush=True)
    b_idx = balanced_binary_indices(train_df["fault_type"].to_numpy(), y_train_bin, seed=42)
    t_b0 = time.time()
    scaler_bin = StandardScaler()
    X_tr_bin_s = scaler_bin.fit_transform(X_train_full[b_idx])
    X_te_bin_s = scaler_bin.transform(X_test_full)

    mlp_bin = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=60,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_bin.fit(X_tr_bin_s, y_train_bin[b_idx])
    bin_train_time = time.time() - t_b0

    bin_train_probs = mlp_bin.predict_proba(X_tr_bin_s)[:, 1]
    bin_train_acc = float(accuracy_score(y_train_bin[b_idx], (bin_train_probs >= best_bin_thr).astype(np.int8)))

    t_inf0 = time.time()
    bin_test_probs = mlp_bin.predict_proba(X_te_bin_s)[:, 1]
    bin_inf_time = time.time() - t_inf0
    bin_test_pred = (bin_test_probs >= best_bin_thr).astype(np.int8)

    bin_acc = float(accuracy_score(y_test_bin, bin_test_pred))
    bin_bal = float(balanced_accuracy_score(y_test_bin, bin_test_pred))
    bin_prec = float(precision_score(y_test_bin, bin_test_pred, zero_division=0))
    bin_rec = float(recall_score(y_test_bin, bin_test_pred, zero_division=0))
    bin_f1 = float(f1_score(y_test_bin, bin_test_pred, zero_division=0))
    bin_auc = float(roc_auc_score(y_test_bin, bin_test_probs))
    bin_prauc = float(average_precision_score(y_test_bin, bin_test_probs))
    bin_cm = confusion_matrix(y_test_bin, bin_test_pred, labels=[0, 1])

    print("\n========== FINAL UNTOUCHED TEST RESULTS: BINARY V2 ==========", flush=True)
    print(f"Train accuracy (balanced): {bin_train_acc*100:.2f}%", flush=True)
    print(f"Test accuracy:             {bin_acc*100:.2f}%", flush=True)
    print(f"Balanced accuracy:         {bin_bal*100:.2f}%", flush=True)
    print(f"Fault precision:           {bin_prec*100:.2f}%", flush=True)
    print(f"Fault recall:              {bin_rec*100:.2f}%", flush=True)
    print(f"Fault F1-score:            {bin_f1*100:.2f}%", flush=True)
    print(f"ROC-AUC / PR-AUC:          {bin_auc:.4f} / {bin_prauc:.4f}", flush=True)
    print("Confusion Matrix:\n", bin_cm, flush=True)

    # ------------------------------------------------------------------
    # Step 4: Train Final Multiclass Classifier V2 on ALL 1,257,768 train rows
    # ------------------------------------------------------------------
    print("\nTraining final Multiclass MLPClassifier V2 on full 1,257,768 train rows...", flush=True)
    t_m0 = time.time()
    scaler_mc = StandardScaler()
    X_tr_mc_s = scaler_mc.fit_transform(X_train_full)
    X_te_mc_s = scaler_mc.transform(X_test_full)

    mlp_mc = MLPClassifier(
        hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=60,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_mc.fit(X_tr_mc_s, y_train_mc)
    mc_train_time = time.time() - t_m0

    mc_train_pred = mlp_mc.predict(X_tr_mc_s)
    mc_train_acc = float(accuracy_score(y_train_mc, mc_train_pred))

    t_minf0 = time.time()
    mc_test_probs = mlp_mc.predict_proba(X_te_mc_s)
    mc_test_pred = np.argmax(mc_test_probs, axis=1)
    mc_inf_time = time.time() - t_minf0

    mc_acc = float(accuracy_score(y_test_mc, mc_test_pred))
    mc_bal = float(balanced_accuracy_score(y_test_mc, mc_test_pred))
    mc_prec = float(precision_score(y_test_mc, mc_test_pred, average="macro", zero_division=0))
    mc_rec = float(recall_score(y_test_mc, mc_test_pred, average="macro", zero_division=0))
    mc_f1 = float(f1_score(y_test_mc, mc_test_pred, average="macro", zero_division=0))
    mc_cm = confusion_matrix(y_test_mc, mc_test_pred, labels=np.arange(len(encoder.classes_)))
    mc_report = classification_report(
        y_test_mc, mc_test_pred, labels=np.arange(len(encoder.classes_)),
        target_names=encoder.classes_, zero_division=0
    )

    healthy_idx = int(np.where(encoder.classes_ == "Healthy")[0][0])
    mc_bin_pred = (mc_test_pred != healthy_idx).astype(np.int8)
    mc_bin_acc = float(accuracy_score(y_test_bin, mc_bin_pred))
    mc_bin_prec = float(precision_score(y_test_bin, mc_bin_pred, zero_division=0))
    mc_bin_rec = float(recall_score(y_test_bin, mc_bin_pred, zero_division=0))
    mc_bin_f1 = float(f1_score(y_test_bin, mc_bin_pred, zero_division=0))

    print("\n========== FINAL UNTOUCHED TEST RESULTS: MULTICLASS V2 ==========", flush=True)
    print(f"Train accuracy:            {mc_train_acc*100:.2f}%", flush=True)
    print(f"Test accuracy:             {mc_acc*100:.2f}%", flush=True)
    print(f"Balanced accuracy:         {mc_bal*100:.2f}%", flush=True)
    print(f"Macro precision/recall/F1: {mc_prec*100:.2f}% / {mc_rec*100:.2f}% / {mc_f1*100:.2f}%", flush=True)
    print(f"Binary-equiv Acc / Recall: {mc_bin_acc*100:.2f}% / {mc_bin_rec*100:.2f}%", flush=True)
    print("\nClassification Report:\n", mc_report, flush=True)

    # Per-recording & per-drive-cycle breakdown on untouched test set
    eval_df = test_df[["recording_id", "drive_cycle", "fault_type"]].copy()
    eval_df["bin_true"] = y_test_bin
    eval_df["bin_pred"] = bin_test_pred
    eval_df["mc_true"] = encoder.inverse_transform(y_test_mc)
    eval_df["mc_pred"] = encoder.inverse_transform(mc_test_pred)

    rec_rows = []
    for rid, grp in eval_df.groupby("recording_id", sort=True):
        rec_rows.append({
            "recording_id": int(rid),
            "drive_cycle": grp["drive_cycle"].iloc[0],
            "actual_fault_type": grp["fault_type"].iloc[0],
            "test_rows": len(grp),
            "binary_accuracy": float(accuracy_score(grp["bin_true"], grp["bin_pred"])),
            "multiclass_accuracy": float(accuracy_score(grp["mc_true"], grp["mc_pred"])),
        })
    pd.DataFrame(rec_rows).to_csv(ARTIFACT_DIR / "per_recording_test_eval_v2.csv", index=False)

    cyc_rows = []
    for cyc, grp in eval_df.groupby("drive_cycle", sort=True):
        cyc_rows.append({
            "drive_cycle": cyc,
            "test_rows": len(grp),
            "binary_accuracy": float(accuracy_score(grp["bin_true"], grp["bin_pred"])),
            "multiclass_accuracy": float(accuracy_score(grp["mc_true"], grp["mc_pred"])),
        })
    pd.DataFrame(cyc_rows).to_csv(ARTIFACT_DIR / "per_drive_cycle_test_eval_v2.csv", index=False)

    # Step 5: Secondary full-cycle unseen-recording generalization refit
    full_cycle_summary = run_full_cycle_cross_eval(df, causal_cols, encoder, best_bin_thr)

    # Step 6: Save v2 pipelines, encoder, metrics, and comparison table
    bin_pipeline = AutoGuardPredictorV2(
        task="binary",
        residual_transformer=res_tf,
        scaler=scaler_bin,
        classifier=mlp_bin,
        feature_names=all_feature_names,
        causal_feature_names=causal_cols,
        train_bounds=train_bounds,
        threshold=best_bin_thr,
    )
    mc_pipeline = AutoGuardPredictorV2(
        task="multiclass",
        residual_transformer=res_tf,
        scaler=scaler_mc,
        classifier=mlp_mc,
        feature_names=all_feature_names,
        causal_feature_names=causal_cols,
        train_bounds=train_bounds,
        label_encoder=encoder,
    )

    bin_model_path = MODEL_DIR / "autoguard_binary_classifier_v2.joblib"
    mc_model_path = MODEL_DIR / "autoguard_best_classifier_v2.joblib"
    enc_path = MODEL_DIR / "fault_label_encoder_v2.joblib"

    joblib.dump(bin_pipeline, bin_model_path)
    joblib.dump(mc_pipeline, mc_model_path)
    joblib.dump(encoder, enc_path)

    # Load v1 artifacts for direct comparison table
    v1_mc = json.loads((ARTIFACT_DIR / "fault_classification_xgboost_v1.json").read_text(encoding="utf-8"))
    v1_bin = json.loads((ARTIFACT_DIR / "binary_fault_report_v1.json").read_text(encoding="utf-8"))
    v1_hgb = json.loads((ARTIFACT_DIR / "hist_gradient_boosting_binary_v1.json").read_text(encoding="utf-8"))

    comp_rows = [
        {
            "version": "v1", "task": "multiclass", "model": "XGBoost_v1", "features": 108,
            "test_accuracy": v1_mc["test_accuracy"], "balanced_accuracy": v1_mc["balanced_accuracy"],
            "fault_precision": v1_mc["macro_precision"], "fault_recall": v1_mc["macro_recall"],
            "f1_score": v1_mc["macro_f1"],
        },
        {
            "version": "v1", "task": "binary", "model": "XGBoost_binary_v1", "features": 107,
            "test_accuracy": v1_bin["test_accuracy"], "balanced_accuracy": v1_bin["balanced_accuracy"],
            "fault_precision": v1_bin["fault_precision"], "fault_recall": v1_bin["fault_recall"],
            "f1_score": v1_bin["fault_f1"],
        },
        {
            "version": "v1", "task": "binary", "model": "HistGradientBoosting_binary_v1", "features": 107,
            "test_accuracy": v1_hgb["test_accuracy"], "balanced_accuracy": v1_hgb["balanced_accuracy"],
            "fault_precision": v1_hgb["fault_precision"], "fault_recall": v1_hgb["fault_recall"],
            "f1_score": v1_hgb["fault_f1"],
        },
        {
            "version": "v2", "task": "binary", "model": "MLP_Binary_V2 (combined166)", "features": len(all_feature_names),
            "test_accuracy": bin_acc, "balanced_accuracy": bin_bal,
            "fault_precision": bin_prec, "fault_recall": bin_rec,
            "f1_score": bin_f1,
        },
        {
            "version": "v2", "task": "multiclass", "model": "MLP_Multiclass_V2 (combined166)", "features": len(all_feature_names),
            "test_accuracy": mc_acc, "balanced_accuracy": mc_bal,
            "fault_precision": mc_prec, "fault_recall": mc_rec,
            "f1_score": mc_f1,
        },
    ]
    pd.DataFrame(comp_rows).to_csv(ARTIFACT_DIR / "model_comparison_v1_vs_v2.csv", index=False)

    bin_report_json = {
        "model": "MLPClassifier (128, 64) Binary V2",
        "feature_set": "combined166 (102 causal + 64 Healthy-only physics residuals)",
        "classes": {"0": "Healthy", "1": "Faulty"},
        "threshold": best_bin_thr,
        "train_accuracy_balanced": bin_train_acc,
        "test_accuracy": bin_acc,
        "balanced_accuracy": bin_bal,
        "fault_precision": bin_prec,
        "fault_recall": bin_rec,
        "fault_f1": bin_f1,
        "roc_auc": bin_auc,
        "pr_auc": bin_prauc,
        "training_rows": int(len(b_idx)),
        "test_rows": int(len(X_test_full)),
        "feature_count": len(all_feature_names),
        "train_time_sec": round(bin_train_time, 2),
        "test_inference_time_sec": round(bin_inf_time, 3),
        "confusion_matrix": bin_cm.tolist(),
        "full_cycle_cross_cycle_eval": full_cycle_summary,
        "limitations": [
            "Fault recordings exist in only 2 simulated RDE drive cycles (Cycle_RDE_Eifel, Cycle_RDE_Eifel2).",
            "17/18 source signals in main_df_standardized.parquet were standardized by the upstream author using all Healthy rows.",
            "Does not support RUL prediction (requires run-to-failure labelled degradation trajectories).",
        ],
    }
    (ARTIFACT_DIR / "binary_fault_report_v2.json").write_text(json.dumps(bin_report_json, indent=4), encoding="utf-8")

    mc_metrics_json = {
        "model": "MLPClassifier (192, 96) Multiclass V2",
        "feature_set": "combined166 (102 causal + 64 Healthy-only physics residuals)",
        "train_accuracy": mc_train_acc,
        "test_accuracy": mc_acc,
        "balanced_accuracy": mc_bal,
        "macro_precision": mc_prec,
        "macro_recall": mc_rec,
        "macro_f1": mc_f1,
        "binary_equiv_accuracy": mc_bin_acc,
        "binary_equiv_fault_precision": mc_bin_prec,
        "binary_equiv_fault_recall": mc_bin_rec,
        "binary_equiv_fault_f1": mc_bin_f1,
        "training_rows": int(len(X_train_full)),
        "test_rows": int(len(X_test_full)),
        "feature_count": len(all_feature_names),
        "classes": encoder.classes_.tolist(),
        "train_time_sec": round(mc_train_time, 2),
        "test_inference_time_sec": round(mc_inf_time, 3),
        "confusion_matrix": mc_cm.tolist(),
        "full_cycle_cross_cycle_eval": full_cycle_summary,
        "limitations": bin_report_json["limitations"],
    }
    (ARTIFACT_DIR / "fault_classification_metrics_v2.json").write_text(json.dumps(mc_metrics_json, indent=4), encoding="utf-8")

    report_txt = [
        "AUTOGUARD AI V2 - FINAL UNTOUCHED TEST REPORT",
        "=" * 60,
        f"Binary Model: MLPClassifier (128, 64), threshold={best_bin_thr:.2f}",
        f"  Train Accuracy (balanced): {bin_train_acc*100:.2f}%",
        f"  Test Accuracy:             {bin_acc*100:.2f}%",
        f"  Balanced Accuracy:         {bin_bal*100:.2f}%",
        f"  Fault Precision:           {bin_prec*100:.2f}%",
        f"  Fault Recall:              {bin_rec*100:.2f}%",
        f"  Fault F1-Score:            {bin_f1*100:.2f}%",
        f"  ROC-AUC / PR-AUC:          {bin_auc:.4f} / {bin_prauc:.4f}",
        f"  Confusion Matrix:\n{np.array2string(bin_cm)}",
        "",
        "Multiclass Model: MLPClassifier (192, 96)",
        f"  Train Accuracy:            {mc_train_acc*100:.2f}%",
        f"  Test Accuracy:             {mc_acc*100:.2f}%",
        f"  Balanced Accuracy:         {mc_bal*100:.2f}%",
        f"  Macro F1-Score:            {mc_f1*100:.2f}%",
        f"  Binary-Equiv Acc / Recall: {mc_bin_acc*100:.2f}% / {mc_bin_rec*100:.2f}%",
        "",
        "Multiclass Classification Report:",
        mc_report,
        "Multiclass Confusion Matrix:",
        np.array2string(mc_cm),
    ]
    (ARTIFACT_DIR / "fault_classification_report_v2.txt").write_text("\n".join(report_txt), encoding="utf-8")

    # Step 7: Reload saved models and verify inference on new sensor readings
    print("\n========== VERIFYING SAVED MODEL INFERENCE ==========", flush=True)
    loaded_bin: AutoGuardPredictorV2 = joblib.load(bin_model_path)
    loaded_mc: AutoGuardPredictorV2 = joblib.load(mc_model_path)

    # Test 1: Single-row sample from test set (17 raw signals only)
    sample_healthy = test_df[test_df["fault_type"] == "Healthy"][SIGNALS].iloc[[500]]
    sample_fault = test_df[test_df["fault_type"] == "MAFLowDrift_70"][SIGNALS].iloc[[500]]
    sample_seq = test_df[test_df["fault_type"] == "MAPLowDrift_70"][SIGNALS].iloc[:25]

    # Out-of-range stress check
    sample_oor = sample_healthy.copy()
    sample_oor["EngRPM"] = 5.0

    t_s0 = time.time()
    out_h_mc = loaded_mc.predict_with_details(sample_healthy)[0]
    single_latency_ms = (time.time() - t_s0) * 1000.0
    out_h_bin = loaded_bin.predict_with_details(sample_healthy)[0]
    out_f_bin = loaded_bin.predict_with_details(sample_fault)[0]
    out_f_mc = loaded_mc.predict_with_details(sample_fault)[0]
    out_seq_mc = loaded_mc.predict_with_details(sample_seq)[-1]
    out_oor = loaded_mc.predict_with_details(sample_oor)[0]

    print(f"Single-row inference latency: {single_latency_ms:.2f} ms", flush=True)
    print("Healthy sample -> Binary:", out_h_bin["predicted_label"], f"conf={out_h_bin['confidence']}", "| MC:", out_h_mc["predicted_label"], f"conf={out_h_mc['confidence']}", flush=True)
    print("MAFLowDrift_70 -> Binary:", out_f_bin["predicted_label"], f"conf={out_f_bin['confidence']}", "| MC:", out_f_mc["predicted_label"], "top_res:", out_f_mc["top_sensor_residuals_z"], flush=True)
    print("MAPLowDrift_70 seq -> MC:", out_seq_mc["predicted_label"], "rec:", out_seq_mc["maintenance_recommendation"], flush=True)
    print("Out-of-range test warnings:", out_oor["range_warnings"], flush=True)

    print("\nALL V2 MODELS AND REPORTS SAVED SUCCESSFULLY.", flush=True)


if __name__ == "__main__":
    main()

