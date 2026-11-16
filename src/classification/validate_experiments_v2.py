"""AutoGuard AI - Version 2 Leak-Free Validation Benchmark.

Evaluates:
- Feature sets: raw_base17 (17), raw_causal102 (102), residuals64 (64),
  base_plus_residuals81 (81), combined166 (166).
- Tasks: Binary (Healthy vs Faulty) and Multiclass (10 classes).
- Validation protocols (STRICTLY on `train` partition; `test` remains untouched):
  1. Chronological tail-of-train validation (0-60% -> 60-80% per recording).
  2. Cross-cycle Leave-One-RDE-Cycle-Out validation (RDE_Eifel <-> RDE_Eifel2).

Inside EVERY fold, PhysicsResidualTransformer and StandardScaler are fit
strictly on that fold's training data (and residuals on Healthy training rows only).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from preprocessing.physics_residuals_v2 import BASE_SIGNALS, PhysicsResidualTransformer

DATA_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"
ARTIFACT_DIR = ROOT / "artifacts"

GROUP1_HEALTHY_CYCLES = [
    "Cycle_RDE_Aachen", "Cycle_WLTC", "Cycle_LA92DDS",
    "Cycle_HWFET", "Cycle_EUDC", "Cycle_Japan11", "Cycle_FTP72",
]
GROUP2_HEALTHY_CYCLES = [
    "Cycle_RDE_Aachen_inv", "Cycle_US06m", "Cycle_UDDS",
    "Cycle_NEDC", "Cycle_Japan1015", "Cycle_ECE",
]


def get_causal_feature_cols(df: pd.DataFrame) -> list[str]:
    meta = {"flag", "drive_cycle", "recording_id", "split", "fault_type", "binary_target"}
    return [c for c in df.columns if c not in meta]


def make_chrono_inner_masks(train_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    is_tr = np.zeros(len(train_df), dtype=bool)
    is_va = np.zeros(len(train_df), dtype=bool)
    for _, idx in train_df.groupby("recording_id", sort=False).groups.items():
        pos = np.asarray(idx)
        cut = int(len(pos) * 0.75)
        is_tr[pos[:cut]] = True
        is_va[pos[cut:]] = True
    return is_tr, is_va


def make_cross_cycle_folds(train_df: pd.DataFrame) -> list[tuple[str, np.ndarray, np.ndarray]]:
    cyc = train_df["drive_cycle"].to_numpy()
    f1_tr = (cyc == "Cycle_RDE_Eifel") | np.isin(cyc, GROUP1_HEALTHY_CYCLES)
    f1_va = (cyc == "Cycle_RDE_Eifel2") | np.isin(cyc, GROUP2_HEALTHY_CYCLES)

    f2_tr = (cyc == "Cycle_RDE_Eifel2") | np.isin(cyc, GROUP2_HEALTHY_CYCLES)
    f2_va = (cyc == "Cycle_RDE_Eifel") | np.isin(cyc, GROUP1_HEALTHY_CYCLES)
    return [
        ("Eifel->Eifel2", f1_tr, f1_va),
        ("Eifel2->Eifel", f2_tr, f2_va),
    ]


def stratified_subsample_idx(y: np.ndarray, n_samples: int, seed: int = 42) -> np.ndarray:
    if len(y) <= n_samples:
        return np.arange(len(y))
    sss = StratifiedShuffleSplit(n_splits=1, train_size=n_samples, random_state=seed)
    idx, _ = next(sss.split(np.zeros(len(y)), y))
    return idx


def build_feature_views(
    X_tr_df: pd.DataFrame,
    y_tr_str: np.ndarray,
    X_va_df: pd.DataFrame,
    causal_cols: list[str],
) -> dict[str, tuple[np.ndarray, np.ndarray, list[str]]]:
    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
    res_tf.fit(X_tr_df, y_tr_str)
    res_tr = res_tf.transform(X_tr_df)
    res_va = res_tf.transform(X_va_df)
    res_cols = list(res_tr.columns)

    raw_base_tr = X_tr_df[BASE_SIGNALS].to_numpy(dtype=np.float32)
    raw_base_va = X_va_df[BASE_SIGNALS].to_numpy(dtype=np.float32)

    raw_causal_tr = X_tr_df[causal_cols].to_numpy(dtype=np.float32)
    raw_causal_va = X_va_df[causal_cols].to_numpy(dtype=np.float32)

    res_arr_tr = res_tr.to_numpy(dtype=np.float32)
    res_arr_va = res_va.to_numpy(dtype=np.float32)

    return {
        "raw_base17": (raw_base_tr, raw_base_va, list(BASE_SIGNALS)),
        "raw_causal102": (raw_causal_tr, raw_causal_va, list(causal_cols)),
        "residuals64": (res_arr_tr, res_arr_va, res_cols),
        "base_plus_residuals81": (
            np.hstack([raw_base_tr, res_arr_tr]),
            np.hstack([raw_base_va, res_arr_va]),
            list(BASE_SIGNALS) + res_cols,
        ),
        "combined166": (
            np.hstack([raw_causal_tr, res_arr_tr]),
            np.hstack([raw_causal_va, res_arr_va]),
            list(causal_cols) + res_cols,
        ),
    }


def eval_binary(y_tr: np.ndarray, prob_tr: np.ndarray, y_va: np.ndarray, prob_va: np.ndarray, threshold: float = 0.5) -> dict:
    pred_tr = (prob_tr >= threshold).astype(np.int8)
    pred_va = (prob_va >= threshold).astype(np.int8)
    return {
        "train_accuracy": float(accuracy_score(y_tr, pred_tr)),
        "val_accuracy": float(accuracy_score(y_va, pred_va)),
        "balanced_accuracy": float(balanced_accuracy_score(y_va, pred_va)),
        "fault_precision": float(precision_score(y_va, pred_va, zero_division=0)),
        "fault_recall": float(recall_score(y_va, pred_va, zero_division=0)),
        "fault_f1": float(f1_score(y_va, pred_va, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_va, prob_va)),
        "pr_auc": float(average_precision_score(y_va, prob_va)),
    }


def eval_multiclass(y_tr: np.ndarray, pred_tr: np.ndarray, y_va: np.ndarray, pred_va: np.ndarray, healthy_idx: int) -> dict:
    y_bin_true = (y_va != healthy_idx).astype(np.int8)
    y_bin_pred = (pred_va != healthy_idx).astype(np.int8)
    return {
        "train_accuracy": float(accuracy_score(y_tr, pred_tr)),
        "val_accuracy": float(accuracy_score(y_va, pred_va)),
        "balanced_accuracy": float(balanced_accuracy_score(y_va, pred_va)),
        "macro_precision": float(precision_score(y_va, pred_va, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_va, pred_va, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_va, pred_va, average="macro", zero_division=0)),
        "binary_equiv_acc": float(accuracy_score(y_bin_true, y_bin_pred)),
        "binary_equiv_fault_recall": float(recall_score(y_bin_true, y_bin_pred, zero_division=0)),
    }


def get_balanced_sample_weights(y: np.ndarray) -> np.ndarray:
    classes, counts = np.unique(y, return_counts=True)
    n = len(y)
    k = len(classes)
    w_map = {c: n / (k * cnt) for c, cnt in zip(classes, counts)}
    return np.array([w_map[v] for v in y], dtype=np.float32)


def run_binary_suite(X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray, y_va: np.ndarray) -> list[dict]:
    results = []
    sw = get_balanced_sample_weights(y_tr)
    sub_idx = stratified_subsample_idx(y_tr, 250_000, seed=42)

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr[sub_idx])
    X_va_s = scaler.transform(X_va)

    # 1. Logistic Regression
    t0 = time.time()
    lr = LogisticRegression(max_iter=300, class_weight="balanced", C=1.0, random_state=42)
    lr.fit(X_tr_s, y_tr[sub_idx])
    res = eval_binary(y_tr[sub_idx], lr.predict_proba(X_tr_s)[:, 1], y_va, lr.predict_proba(X_va_s)[:, 1])
    res.update({"model": "LogisticRegression", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 2. MLPClassifier
    t0 = time.time()
    mlp = MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=25, early_stopping=True,
                        validation_fraction=0.1, batch_size=2048, random_state=42)
    mlp.fit(X_tr_s, y_tr[sub_idx])
    res = eval_binary(y_tr[sub_idx], mlp.predict_proba(X_tr_s)[:, 1], y_va, mlp.predict_proba(X_va_s)[:, 1])
    res.update({"model": "MLP(64,32)", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 3. ExtraTrees
    t0 = time.time()
    et = ExtraTreesClassifier(
        n_estimators=80, max_depth=18, min_samples_leaf=10,
        class_weight="balanced", n_jobs=-1, random_state=42
    )
    et.fit(X_tr[sub_idx], y_tr[sub_idx])
    res = eval_binary(y_tr[sub_idx], et.predict_proba(X_tr[sub_idx])[:, 1], y_va, et.predict_proba(X_va)[:, 1])
    res.update({"model": "ExtraTrees", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 4. HistGradientBoosting (full fold)
    t0 = time.time()
    hgb = HistGradientBoostingClassifier(
        max_iter=150, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=50,
        l2_regularization=2.0, class_weight="balanced", early_stopping=True,
        validation_fraction=0.1, random_state=42
    )
    hgb.fit(X_tr, y_tr)
    res = eval_binary(y_tr, hgb.predict_proba(X_tr)[:, 1], y_va, hgb.predict_proba(X_va)[:, 1])
    res.update({"model": "HistGradientBoosting", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 5. XGBoost (full fold)
    t0 = time.time()
    xgb = XGBClassifier(
        objective="binary:logistic", eval_metric="logloss", tree_method="hist",
        n_estimators=200, max_depth=6, learning_rate=0.08, subsample=0.8,
        colsample_bytree=0.8, reg_lambda=2.0, n_jobs=-1, random_state=42
    )
    xgb.fit(X_tr, y_tr, sample_weight=sw)
    res = eval_binary(y_tr, xgb.predict_proba(X_tr)[:, 1], y_va, xgb.predict_proba(X_va)[:, 1])
    res.update({"model": "XGBoost", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 6. CatBoost (full fold)
    t0 = time.time()
    cb = CatBoostClassifier(
        iterations=250, depth=6, learning_rate=0.08, auto_class_weights="Balanced",
        thread_count=-1, random_seed=42, verbose=0
    )
    cb.fit(X_tr, y_tr)
    res = eval_binary(y_tr, cb.predict_proba(X_tr)[:, 1], y_va, cb.predict_proba(X_va)[:, 1])
    res.update({"model": "CatBoost", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    return results


def run_multiclass_suite(
    X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray, y_va: np.ndarray, healthy_idx: int
) -> list[dict]:
    results = []
    sub_idx = stratified_subsample_idx(y_tr, 250_000, seed=42)
    X_tr_sub = X_tr[sub_idx]
    y_tr_sub = y_tr[sub_idx]
    sw_sub = get_balanced_sample_weights(y_tr_sub)

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr_sub)
    X_va_s = scaler.transform(X_va)

    # 1. LogisticRegression
    t0 = time.time()
    lr = LogisticRegression(max_iter=300, class_weight="balanced", C=1.0, random_state=42)
    lr.fit(X_tr_s, y_tr_sub)
    res = eval_multiclass(y_tr_sub, lr.predict(X_tr_s), y_va, lr.predict(X_va_s), healthy_idx)
    res.update({"model": "LogisticRegression", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 2. MLPClassifier
    t0 = time.time()
    mlp = MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=25, early_stopping=True,
                        validation_fraction=0.1, batch_size=2048, random_state=42)
    mlp.fit(X_tr_s, y_tr_sub)
    res = eval_multiclass(y_tr_sub, mlp.predict(X_tr_s), y_va, mlp.predict(X_va_s), healthy_idx)
    res.update({"model": "MLP(128,64)", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 3. ExtraTrees
    t0 = time.time()
    et = ExtraTreesClassifier(
        n_estimators=80, max_depth=18, min_samples_leaf=10,
        class_weight="balanced", n_jobs=-1, random_state=42
    )
    et.fit(X_tr_sub, y_tr_sub)
    res = eval_multiclass(y_tr_sub, et.predict(X_tr_sub), y_va, et.predict(X_va), healthy_idx)
    res.update({"model": "ExtraTrees", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 4. HistGradientBoosting (on stratified 250k for fair fast ablation)
    t0 = time.time()
    hgb = HistGradientBoostingClassifier(
        max_iter=120, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=50,
        l2_regularization=2.0, class_weight="balanced", early_stopping=True,
        validation_fraction=0.1, random_state=42
    )
    hgb.fit(X_tr_sub, y_tr_sub)
    res = eval_multiclass(y_tr_sub, hgb.predict(X_tr_sub), y_va, hgb.predict(X_va), healthy_idx)
    res.update({"model": "HistGradientBoosting", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    # 5. XGBoost (on stratified 250k for fair fast ablation)
    t0 = time.time()
    xgb = XGBClassifier(
        objective="multi:softprob", num_class=10, eval_metric="mlogloss", tree_method="hist",
        n_estimators=150, max_depth=6, learning_rate=0.08, subsample=0.8,
        colsample_bytree=0.8, reg_lambda=2.0, n_jobs=-1, random_state=42
    )
    xgb.fit(X_tr_sub, y_tr_sub, sample_weight=sw_sub)
    res = eval_multiclass(y_tr_sub, xgb.predict(X_tr_sub), y_va, xgb.predict(X_va), healthy_idx)
    res.update({"model": "XGBoost", "fit_sec": round(time.time() - t0, 2)})
    results.append(res)

    return results


def main() -> None:
    print("=" * 75, flush=True)
    print("AUTOGUARD AI V2 - VALIDATION BENCHMARK (TEST SET COMPLETELY UNTOUCHED)", flush=True)
    print("=" * 75, flush=True)

    df = pd.read_parquet(DATA_PATH)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    del df

    causal_cols = get_causal_feature_cols(train_df)
    encoder = LabelEncoder()
    y_all_mc = encoder.fit_transform(train_df["fault_type"])
    y_all_bin = train_df["binary_target"].to_numpy(dtype=np.int8)
    healthy_idx = int(np.where(encoder.classes_ == "Healthy")[0][0])

    all_bin_rows = []
    all_mc_rows = []

    # Protocol 1: Chronological tail-of-train validation (0-60% -> 60-80%)
    tr_c, va_c = make_chrono_inner_masks(train_df)
    print(f"\n[Protocol 1] Chronological inner split: train={tr_c.sum()}, val={va_c.sum()}", flush=True)
    views_c = build_feature_views(
        train_df.loc[tr_c], train_df.loc[tr_c, "fault_type"].to_numpy(),
        train_df.loc[va_c], causal_cols
    )

    for view_name in ["raw_base17", "raw_causal102", "residuals64", "base_plus_residuals81", "combined166"]:
        X_tr, X_va, cols = views_c[view_name]
        print(f"\n--- Chrono Val | Feature View: {view_name} (d={len(cols)}) ---", flush=True)
        b_res = run_binary_suite(X_tr, y_all_bin[tr_c], X_va, y_all_bin[va_c])
        for r in b_res:
            r.update({"protocol": "chronological_inner", "feature_view": view_name, "n_features": len(cols)})
            all_bin_rows.append(r)
            print(f"  [BIN] {r['model']:<22} tr={r['train_accuracy']*100:5.2f}% va={r['val_accuracy']*100:5.2f}% "
                  f"bal={r['balanced_accuracy']*100:5.2f}% prec={r['fault_precision']*100:5.2f}% "
                  f"rec={r['fault_recall']*100:5.2f}% f1={r['fault_f1']*100:5.2f}% auc={r['roc_auc']:.4f} ({r['fit_sec']}s)", flush=True)

        m_res = run_multiclass_suite(X_tr, y_all_mc[tr_c], X_va, y_all_mc[va_c], healthy_idx)
        for r in m_res:
            r.update({"protocol": "chronological_inner", "feature_view": view_name, "n_features": len(cols)})
            all_mc_rows.append(r)
            print(f"  [MC ] {r['model']:<22} tr={r['train_accuracy']*100:5.2f}% va={r['val_accuracy']*100:5.2f}% "
                  f"bal={r['balanced_accuracy']*100:5.2f}% macroF1={r['macro_f1']*100:5.2f}% "
                  f"binRec={r['binary_equiv_fault_recall']*100:5.2f}% ({r['fit_sec']}s)", flush=True)

    # Protocol 2: Cross-Cycle Leave-One-RDE-Cycle-Out validation (within train only)
    folds = make_cross_cycle_folds(train_df)
    for fold_name, f_tr, f_va in folds:
        print(f"\n[Protocol 2] Cross-Cycle Fold {fold_name}: train={f_tr.sum()}, val={f_va.sum()}", flush=True)
        views_f = build_feature_views(
            train_df.loc[f_tr], train_df.loc[f_tr, "fault_type"].to_numpy(),
            train_df.loc[f_va], causal_cols
        )
        for view_name in ["raw_causal102", "residuals64", "base_plus_residuals81", "combined166"]:
            X_tr, X_va, cols = views_f[view_name]
            print(f"\n--- Cross-Cycle ({fold_name}) | Feature View: {view_name} (d={len(cols)}) ---", flush=True)
            b_res = run_binary_suite(X_tr, y_all_bin[f_tr], X_va, y_all_bin[f_va])
            for r in b_res:
                r.update({"protocol": f"cross_cycle_{fold_name}", "feature_view": view_name, "n_features": len(cols)})
                all_bin_rows.append(r)
                print(f"  [BIN] {r['model']:<22} tr={r['train_accuracy']*100:5.2f}% va={r['val_accuracy']*100:5.2f}% "
                      f"bal={r['balanced_accuracy']*100:5.2f}% prec={r['fault_precision']*100:5.2f}% "
                      f"rec={r['fault_recall']*100:5.2f}% f1={r['fault_f1']*100:5.2f}% auc={r['roc_auc']:.4f} ({r['fit_sec']}s)", flush=True)

            m_res = run_multiclass_suite(X_tr, y_all_mc[f_tr], X_va, y_all_mc[f_va], healthy_idx)
            for r in m_res:
                r.update({"protocol": f"cross_cycle_{fold_name}", "feature_view": view_name, "n_features": len(cols)})
                all_mc_rows.append(r)
                print(f"  [MC ] {r['model']:<22} tr={r['train_accuracy']*100:5.2f}% va={r['val_accuracy']*100:5.2f}% "
                      f"bal={r['balanced_accuracy']*100:5.2f}% macroF1={r['macro_f1']*100:5.2f}% "
                      f"binRec={r['binary_equiv_fault_recall']*100:5.2f}% ({r['fit_sec']}s)", flush=True)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(all_bin_rows).to_csv(ARTIFACT_DIR / "validation_binary_benchmark_v2.csv", index=False)
    pd.DataFrame(all_mc_rows).to_csv(ARTIFACT_DIR / "validation_multiclass_benchmark_v2.csv", index=False)
    print("\nSaved validation benchmark CSVs in artifacts/.", flush=True)


if __name__ == "__main__":
    main()
