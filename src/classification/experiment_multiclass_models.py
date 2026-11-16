"""AutoGuard AI V2 - Phase 3: Supervised Model Experiments.

Benchmarks candidate multiclass models STRICTLY on the inner validation split:
- Training: is_tr (0-60% of recordings chronologically, 943,326 samples)
- Validation: is_va (60-80% of recordings chronologically, 314,442 samples)
- Untouched Test: 80-100% of recordings (NEVER touched during Phase 3)

Candidates:
1. Baseline MLP (192, 96) (Unweighted Direct 10-Class)
2. Class-Balanced MLP (128, 64) (Direct 10-Class)
3. HistGradientBoosting (class_weight="balanced")
4. XGBoost (tree_method="hist", balanced sample weights)
5. ExtraTrees (class_weight="balanced")
6. Soft-Voting Ensemble (MLP_bal + HGB_bal + XGB_bal)
7. Two-Stage Cascaded Classifier (Binary Gate -> 9-Class Fault Isolator)
8. Hierarchical 3-Stage Cascaded Classifier (Binary -> Subsystem -> Severity)

Logs all metrics:
- Accuracy, Balanced Accuracy, Macro Precision, Macro Recall, Macro F1
- Binary-equivalent Accuracy and Binary-equivalent Fault Recall
- Training time (sec) and inference time per sample (ms)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from preprocessing.physics_residuals_v2 import BASE_SIGNALS, PhysicsResidualTransformer

DATA_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"
ARTIFACT_DIR = ROOT / "artifacts"


def get_causal_cols(df: pd.DataFrame) -> list[str]:
    meta = {"flag", "drive_cycle", "recording_id", "split", "fault_type", "binary_target"}
    return [c for c in df.columns if c not in meta]


def make_chrono_inner_masks(train_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Inner chronological split: 0-75% train, 75-100% validation per recording in train_df."""
    is_tr = np.zeros(len(train_df), dtype=bool)
    is_va = np.zeros(len(train_df), dtype=bool)
    for _, idx in train_df.groupby("recording_id", sort=False).groups.items():
        pos = np.asarray(idx)
        cut = int(len(pos) * 0.75)
        is_tr[pos[:cut]] = True
        is_va[pos[cut:]] = True
    return is_tr, is_va


def balanced_subsample_idx(y: np.ndarray, max_per_class: int, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    parts = []
    for cls in np.unique(y):
        cls_idx = np.where(y == cls)[0]
        if len(cls_idx) > max_per_class:
            cls_idx = rng.choice(cls_idx, size=max_per_class, replace=False)
        parts.append(cls_idx)
    out = np.concatenate(parts)
    rng.shuffle(out)
    return out


def stratified_idx(y: np.ndarray, n_samples: int, seed: int = 42) -> np.ndarray:
    if len(y) <= n_samples:
        return np.arange(len(y))
    sss = StratifiedShuffleSplit(n_splits=1, train_size=n_samples, random_state=seed)
    idx, _ = next(sss.split(np.zeros(len(y)), y))
    return idx


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, healthy_idx: int) -> dict:
    acc = float(accuracy_score(y_true, y_pred))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    rec = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))

    # Binary equivalent
    y_bin_true = (y_true != healthy_idx).astype(np.int8)
    y_bin_pred = (y_pred != healthy_idx).astype(np.int8)
    bin_acc = float(accuracy_score(y_bin_true, y_bin_pred))
    bin_rec = float(recall_score(y_bin_true, y_bin_pred, zero_division=0))
    bin_prec = float(precision_score(y_bin_true, y_bin_pred, zero_division=0))
    bin_f1 = float(f1_score(y_bin_true, y_bin_pred, zero_division=0))

    return {
        "accuracy": acc,
        "balanced_accuracy": bal_acc,
        "macro_precision": prec,
        "macro_recall": rec,
        "macro_f1": f1,
        "binary_equiv_accuracy": bin_acc,
        "binary_equiv_fault_recall": bin_rec,
        "binary_equiv_fault_precision": bin_prec,
        "binary_equiv_fault_f1": bin_f1,
    }


def run_experiments() -> list[dict]:
    print("=" * 80)
    print("PHASE 3: SUPERVISED MULTICLASS MODEL BENCHMARKING (VALIDATION ONLY)")
    print("=" * 80)

    print("Loading engine_features_v2.parquet...", flush=True)
    df = pd.read_parquet(DATA_PATH)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    del df

    causal_cols = get_causal_cols(train_df)
    encoder = LabelEncoder()
    encoder.fit(train_df["fault_type"])
    classes = encoder.classes_
    healthy_idx = int(np.where(classes == "Healthy")[0][0])

    print(f"Total train partition: {len(train_df):,} rows")
    tr_mask, va_mask = make_chrono_inner_masks(train_df)
    print(f"Inner Train (0-75%): {tr_mask.sum():,} rows | Inner Validation (75-100%): {va_mask.sum():,} rows")

    X_tr_df = train_df.loc[tr_mask].reset_index(drop=True)
    X_va_df = train_df.loc[va_mask].reset_index(drop=True)
    y_tr_str = X_tr_df["fault_type"].to_numpy()
    y_va_str = X_va_df["fault_type"].to_numpy()
    y_tr_mc = encoder.transform(y_tr_str)
    y_va_mc = encoder.transform(y_va_str)
    y_tr_bin = (y_tr_str != "Healthy").astype(np.int8)
    y_va_bin = (y_va_str != "Healthy").astype(np.int8)

    # 1. Physics Residual Transformer fitted strictly on inner train
    print("\nFitting PhysicsResidualTransformer on inner train Healthy rows...", flush=True)
    t0 = time.time()
    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
    res_tf.fit(X_tr_df, y_tr_str)
    res_tr = res_tf.transform(X_tr_df).to_numpy(dtype=np.float32)
    res_va = res_tf.transform(X_va_df).to_numpy(dtype=np.float32)
    print(f"Residuals transformed in {time.time()-t0:.2f}s (d={res_tr.shape[1]})")

    raw_causal_tr = X_tr_df[causal_cols].to_numpy(dtype=np.float32)
    raw_causal_va = X_va_df[causal_cols].to_numpy(dtype=np.float32)

    X_tr_comb = np.hstack([raw_causal_tr, res_tr])
    X_va_comb = np.hstack([raw_causal_va, res_va])
    print(f"Combined feature matrix: Train {X_tr_comb.shape}, Val {X_va_comb.shape}")

    # Standard scaling fitted on inner train
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr_comb)
    X_va_s = scaler.transform(X_va_comb)

    results = []

    # -------------------------------------------------------------
    # Candidate 1: Baseline MLP (192, 96) (Natural Prior / Unweighted)
    # -------------------------------------------------------------
    print("\n[Candidate 1] Training Baseline MLP (192, 96) Unweighted...", flush=True)
    idx_strat = stratified_idx(y_tr_mc, 350_000, seed=42)
    t_start = time.time()
    mlp_base = MLPClassifier(
        hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=45,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_base.fit(X_tr_s[idx_strat], y_tr_mc[idx_strat])
    fit_time = time.time() - t_start

    t_inf0 = time.time()
    p_c1 = mlp_base.predict_proba(X_va_s)
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_s) * 1000
    pred_c1 = np.argmax(p_c1, axis=1)

    m1 = evaluate_predictions(y_va_mc, pred_c1, healthy_idx)
    m1.update({"candidate": "C1_MLP_Baseline_Unweighted", "fit_time_sec": fit_time, "inf_ms": inf_time_per_sample})
    results.append(m1)
    print(f"  -> Acc: {m1['accuracy']*100:.2f}% | BalAcc: {m1['balanced_accuracy']*100:.2f}% | MacroF1: {m1['macro_f1']*100:.2f}% | Fit: {fit_time:.1f}s")

    # -------------------------------------------------------------
    # Candidate 2: Class-Balanced MLP (128, 64)
    # -------------------------------------------------------------
    print("\n[Candidate 2] Training Class-Balanced MLP (128, 64)...", flush=True)
    # Balanced subsample: equal samples per class (35,000 per class = 350,000 total)
    idx_bal = balanced_subsample_idx(y_tr_mc, max_per_class=35_000, seed=42)
    t_start = time.time()
    mlp_bal = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=45,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_bal.fit(X_tr_s[idx_bal], y_tr_mc[idx_bal])
    fit_time = time.time() - t_start

    t_inf0 = time.time()
    p_c2 = mlp_bal.predict_proba(X_va_s)
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_s) * 1000
    pred_c2 = np.argmax(p_c2, axis=1)

    m2 = evaluate_predictions(y_va_mc, pred_c2, healthy_idx)
    m2.update({"candidate": "C2_MLP_Class_Balanced", "fit_time_sec": fit_time, "inf_ms": inf_time_per_sample})
    results.append(m2)
    print(f"  -> Acc: {m2['accuracy']*100:.2f}% | BalAcc: {m2['balanced_accuracy']*100:.2f}% | MacroF1: {m2['macro_f1']*100:.2f}% | Fit: {fit_time:.1f}s")

    # -------------------------------------------------------------
    # Candidate 3: HistGradientBoosting (class_weight="balanced")
    # -------------------------------------------------------------
    print("\n[Candidate 3] Training HistGradientBoosting (class_weight='balanced')...", flush=True)
    t_start = time.time()
    hgb = HistGradientBoostingClassifier(
        max_iter=150, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=50,
        l2_regularization=2.0, class_weight="balanced", early_stopping=True,
        validation_fraction=0.1, random_state=42
    )
    hgb.fit(X_tr_comb[idx_strat], y_tr_mc[idx_strat])
    fit_time = time.time() - t_start

    t_inf0 = time.time()
    p_c3 = hgb.predict_proba(X_va_comb)
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_comb) * 1000
    pred_c3 = np.argmax(p_c3, axis=1)

    m3 = evaluate_predictions(y_va_mc, pred_c3, healthy_idx)
    m3.update({"candidate": "C3_HistGradientBoosting_Balanced", "fit_time_sec": fit_time, "inf_ms": inf_time_per_sample})
    results.append(m3)
    print(f"  -> Acc: {m3['accuracy']*100:.2f}% | BalAcc: {m3['balanced_accuracy']*100:.2f}% | MacroF1: {m3['macro_f1']*100:.2f}% | Fit: {fit_time:.1f}s")

    # -------------------------------------------------------------
    # Candidate 4: XGBoost (tree_method="hist", balanced weights)
    # -------------------------------------------------------------
    print("\n[Candidate 4] Training XGBoost (tree_method='hist', balanced weights)...", flush=True)
    sw_tr = compute_sample_weight("balanced", y_tr_mc[idx_strat])
    t_start = time.time()
    xgb = XGBClassifier(
        n_estimators=120, learning_rate=0.08, max_depth=6, subsample=0.8,
        colsample_bytree=0.8, tree_method="hist", random_state=42, n_jobs=-1
    )
    xgb.fit(X_tr_comb[idx_strat], y_tr_mc[idx_strat], sample_weight=sw_tr)
    fit_time = time.time() - t_start

    t_inf0 = time.time()
    p_c4 = xgb.predict_proba(X_va_comb)
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_comb) * 1000
    pred_c4 = np.argmax(p_c4, axis=1)

    m4 = evaluate_predictions(y_va_mc, pred_c4, healthy_idx)
    m4.update({"candidate": "C4_XGBoost_Hist_Balanced", "fit_time_sec": fit_time, "inf_ms": inf_time_per_sample})
    results.append(m4)
    print(f"  -> Acc: {m4['accuracy']*100:.2f}% | BalAcc: {m4['balanced_accuracy']*100:.2f}% | MacroF1: {m4['macro_f1']*100:.2f}% | Fit: {fit_time:.1f}s")

    # -------------------------------------------------------------
    # Candidate 5: ExtraTrees (class_weight="balanced")
    # -------------------------------------------------------------
    print("\n[Candidate 5] Training ExtraTrees (class_weight='balanced')...", flush=True)
    idx_et = stratified_idx(y_tr_mc, 150_000, seed=42)
    t_start = time.time()
    et = ExtraTreesClassifier(
        n_estimators=100, max_depth=20, min_samples_split=10,
        class_weight="balanced", n_jobs=-1, random_state=42
    )
    et.fit(X_tr_comb[idx_et], y_tr_mc[idx_et])
    fit_time = time.time() - t_start

    t_inf0 = time.time()
    p_c5 = et.predict_proba(X_va_comb)
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_comb) * 1000
    pred_c5 = np.argmax(p_c5, axis=1)

    m5 = evaluate_predictions(y_va_mc, pred_c5, healthy_idx)
    m5.update({"candidate": "C5_ExtraTrees_Balanced", "fit_time_sec": fit_time, "inf_ms": inf_time_per_sample})
    results.append(m5)
    print(f"  -> Acc: {m5['accuracy']*100:.2f}% | BalAcc: {m5['balanced_accuracy']*100:.2f}% | MacroF1: {m5['macro_f1']*100:.2f}% | Fit: {fit_time:.1f}s")

    # -------------------------------------------------------------
    # Candidate 6: Soft-Voting Ensemble (MLP_bal + HGB_bal + XGB_bal)
    # -------------------------------------------------------------
    print("\n[Candidate 6] Evaluating Soft-Voting Ensemble (0.4 MLP + 0.35 HGB + 0.25 XGB)...", flush=True)
    t_inf0 = time.time()
    p_c6 = 0.40 * p_c2 + 0.35 * p_c3 + 0.25 * p_c4
    inf_time_per_sample = (time.time() - t_inf0) / len(X_va_comb) * 1000
    pred_c6 = np.argmax(p_c6, axis=1)

    m6 = evaluate_predictions(y_va_mc, pred_c6, healthy_idx)
    m6.update({"candidate": "C6_Soft_Voting_Ensemble", "fit_time_sec": m2["fit_time_sec"] + m3["fit_time_sec"] + m4["fit_time_sec"], "inf_ms": inf_time_per_sample})
    results.append(m6)
    print(f"  -> Acc: {m6['accuracy']*100:.2f}% | BalAcc: {m6['balanced_accuracy']*100:.2f}% | MacroF1: {m6['macro_f1']*100:.2f}%")

    # -------------------------------------------------------------
    # Candidate 7: Two-Stage Cascaded Classifier (Binary Gate -> 9-Class Isolator)
    # -------------------------------------------------------------
    print("\n[Candidate 7] Training Two-Stage Cascaded Classifier...", flush=True)
    t_start = time.time()

    # Stage 1: Binary Classifier (MLP 128, 64 balanced 150k healthy + 150k fault)
    idx_bin = balanced_subsample_idx(y_tr_bin, max_per_class=150_000, seed=42)
    mlp_bin = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=45,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_bin.fit(X_tr_s[idx_bin], y_tr_bin[idx_bin])

    # Stage 2: 9-Class Fault Isolator trained strictly on Faulty rows
    fault_mask_tr = (y_tr_mc != healthy_idx)
    fault_classes = sorted([c for c in range(len(classes)) if c != healthy_idx])
    f9_map = {c: i for i, c in enumerate(fault_classes)}
    inv_f9_map = {i: c for c, i in f9_map.items()}

    y_tr_f9 = np.array([f9_map[c] for c in y_tr_mc[fault_mask_tr]])
    idx_f9 = stratified_idx(y_tr_f9, 300_000, seed=42)

    scaler_f9 = StandardScaler()
    X_tr_f9_s = scaler_f9.fit_transform(X_tr_comb[fault_mask_tr][idx_f9])
    X_va_f9_s = scaler_f9.transform(X_va_comb)

    mlp_f9 = MLPClassifier(
        hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=45,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_f9.fit(X_tr_f9_s, y_tr_f9[idx_f9])
    fit_time_c7 = time.time() - t_start

    # Evaluate on Validation across candidate binary thresholds (0.40, 0.45, 0.50, 0.55)
    t_inf0 = time.time()
    p_bin_va = mlp_bin.predict_proba(X_va_s)[:, 1]
    p_f9_va = mlp_f9.predict_proba(X_va_f9_s)
    pred_f9_raw = np.argmax(p_f9_va, axis=1)
    pred_f9_global = np.array([inv_f9_map[i] for i in pred_f9_raw])

    best_thr = 0.45
    best_c7_f1 = -1.0
    best_pred_c7 = None

    for thr in [0.35, 0.40, 0.45, 0.50, 0.55]:
        pred_cand = np.where(p_bin_va >= thr, pred_f9_global, healthy_idx)
        score_f1 = f1_score(y_va_mc, pred_cand, average="macro", zero_division=0)
        print(f"  Stage 1 Threshold = {thr:.2f} -> Val MacroF1 = {score_f1*100:.2f}%", flush=True)
        if score_f1 > best_c7_f1:
            best_c7_f1 = score_f1
            best_thr = thr
            best_pred_c7 = pred_cand

    inf_time_c7 = (time.time() - t_inf0) / len(X_va_s) * 1000
    m7 = evaluate_predictions(y_va_mc, best_pred_c7, healthy_idx)
    m7.update({"candidate": f"C7_TwoStage_Cascaded (thr={best_thr:.2f})", "fit_time_sec": fit_time_c7, "inf_ms": inf_time_c7})
    results.append(m7)
    print(f"  -> Acc: {m7['accuracy']*100:.2f}% | BalAcc: {m7['balanced_accuracy']*100:.2f}% | MacroF1: {m7['macro_f1']*100:.2f}% | Fit: {fit_time_c7:.1f}s")

    # -------------------------------------------------------------
    # Candidate 8: Hierarchical 3-Stage Cascaded Classifier
    # -------------------------------------------------------------
    print("\n[Candidate 8] Training Hierarchical 3-Stage Cascaded Classifier...", flush=True)
    # Stage 1: Healthy vs Faulty (mlp_bin from C7)
    # Stage 2: Subsystem Isolator (EGR=0, MAF=1, MAP=2)
    t_start = time.time()
    def get_subsystem(cls_name: str) -> int:
        if "EGVClog" in cls_name:
            return 0
        elif "MAFLowDrift" in cls_name:
            return 1
        elif "MAPLowDrift" in cls_name:
            return 2
        return -1

    subsystems_tr = np.array([get_subsystem(classes[c]) for c in y_tr_mc[fault_mask_tr]])
    subsystems_tr_sub = subsystems_tr[idx_f9]
    y_tr_f9_sub = y_tr_f9[idx_f9]

    mlp_subsys = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=35,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_subsys.fit(X_tr_f9_s, subsystems_tr_sub)

    # Stage 3: Severity isolator for each subsystem
    # EGR severities: 10, 20, 30
    egr_mask = (subsystems_tr_sub == 0)
    egr_cls = y_tr_f9_sub[egr_mask]
    egr_map = {c: i for i, c in enumerate(np.unique(egr_cls))}
    inv_egr_map = {i: c for c, i in egr_map.items()}
    mlp_egr = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=35, random_state=42)
    mlp_egr.fit(X_tr_f9_s[egr_mask], np.array([egr_map[c] for c in egr_cls]))

    # MAF severities: 70, 80, 90
    maf_mask = (subsystems_tr_sub == 1)
    maf_cls = y_tr_f9_sub[maf_mask]
    maf_map = {c: i for i, c in enumerate(np.unique(maf_cls))}
    inv_maf_map = {i: c for c, i in maf_map.items()}
    mlp_maf = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=35, random_state=42)
    mlp_maf.fit(X_tr_f9_s[maf_mask], np.array([maf_map[c] for c in maf_cls]))

    # MAP severities: 70, 80, 90
    map_mask = (subsystems_tr_sub == 2)
    map_cls = y_tr_f9_sub[map_mask]
    map_map = {c: i for i, c in enumerate(np.unique(map_cls))}
    inv_map_map = {i: c for c, i in map_map.items()}
    mlp_map = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=35, random_state=42)
    mlp_map.fit(X_tr_f9_s[map_mask], np.array([map_map[c] for c in map_cls]))

    fit_time_c8 = time.time() - t_start

    # Predict hierarchical
    t_inf0 = time.time()
    pred_subsys = mlp_subsys.predict(X_va_f9_s)
    p_egr = mlp_egr.predict(X_va_f9_s)
    p_maf = mlp_maf.predict(X_va_f9_s)
    p_map = mlp_map.predict(X_va_f9_s)

    egr_mapped = np.array([inv_f9_map[inv_egr_map[p]] for p in p_egr])
    maf_mapped = np.array([inv_f9_map[inv_maf_map[p]] for p in p_maf])
    map_mapped = np.array([inv_f9_map[inv_map_map[p]] for p in p_map])

    pred_h3_fault = np.where(pred_subsys == 0, egr_mapped,
                             np.where(pred_subsys == 1, maf_mapped, map_mapped))

    pred_c8 = np.where(p_bin_va >= best_thr, pred_h3_fault, healthy_idx)
    inf_time_c8 = (time.time() - t_inf0) / len(X_va_s) * 1000

    m8 = evaluate_predictions(y_va_mc, pred_c8, healthy_idx)
    m8.update({"candidate": "C8_Hierarchical_3Stage", "fit_time_sec": fit_time_c8, "inf_ms": inf_time_c8})
    results.append(m8)
    print(f"  -> Acc: {m8['accuracy']*100:.2f}% | BalAcc: {m8['balanced_accuracy']*100:.2f}% | MacroF1: {m8['macro_f1']*100:.2f}% | Fit: {fit_time_c8:.1f}s")

    # -------------------------------------------------------------
    # Summary Table of All Candidates
    # -------------------------------------------------------------
    res_df = pd.DataFrame(results)
    out_csv = ARTIFACT_DIR / "phase3_candidates_validation_benchmark.csv"
    res_df.to_csv(out_csv, index=False)
    print(f"\nAll candidate benchmarks saved to {out_csv}", flush=True)

    print("\n" + "=" * 95)
    print(f"{'CANDIDATE':<32} {'ACCURACY':<10} {'BAL_ACC':<10} {'MACRO_F1':<10} {'BIN_REC':<10} {'FIT_TIME':<10}")
    print("-" * 95)
    for r in results:
        print(f"{r['candidate']:<32} {r['accuracy']*100:6.2f}%   {r['balanced_accuracy']*100:6.2f}%   {r['macro_f1']*100:6.2f}%   {r['binary_equiv_fault_recall']*100:6.2f}%   {r['fit_time_sec']:6.1f}s")
    print("=" * 95 + "\n")

    return results


if __name__ == "__main__":
    run_experiments()
