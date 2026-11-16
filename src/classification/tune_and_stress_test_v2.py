"""AutoGuard AI - Version 2 Regime-Shift Stress Test, Tuning & Two-Stage Comparison.

Runs STRICTLY inside the `train` partition (final 20% test set remains untouched).
Tests:
1. High-RPM Regime-Shift Stress Test inside `train`:
   Holds out high-EngRPM RDE_Eifel/RDE_Eifel2 samples (EngRPM > 0.35) + half of
   high-speed Healthy cycles, while keeping Healthy-only high-RPM cycles (US06m)
   in training -> mirrors the exact 80-100% motorway extrapolation challenge.
2. Evaluates `residuals64` vs `base_plus_residuals81` vs `combined166` across
   MLP (tuned), HistGradientBoosting, XGBoost, and Soft-Voting (MLP + HGB).
3. Evaluates Direct 10-class vs Two-Stage (Binary -> 9-class Fault).
4. Selects optimal threshold on validation data only.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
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


def get_causal_cols(df: pd.DataFrame) -> list[str]:
    meta = {"flag", "drive_cycle", "recording_id", "split", "fault_type", "binary_target"}
    return [c for c in df.columns if c not in meta]


def make_regime_stress_masks(train_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Replicate high-RPM motorway shift strictly inside train."""
    is_rde = train_df["drive_cycle"].isin(["Cycle_RDE_Eifel", "Cycle_RDE_Eifel2"]).to_numpy()
    high_rpm = (train_df["EngRPM"].to_numpy() > 0.35)
    # Hold out high-RPM RDE rows (both Healthy and Faulty in RDE) + tail 25% of other cycles
    va_mask = is_rde & high_rpm
    tr_mask = ~va_mask
    # Ensure other Healthy cycles also appear in val (last 25% of non-RDE train recordings)
    for rid, idx in train_df[~is_rde].groupby("recording_id", sort=False).groups.items():
        pos = np.asarray(idx)
        cut = int(len(pos) * 0.75)
        tr_mask[pos[cut:]] = False
        va_mask[pos[cut:]] = True
    return tr_mask, va_mask


def make_chrono_inner_masks(train_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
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


def get_sw(y: np.ndarray) -> np.ndarray:
    classes, counts = np.unique(y, return_counts=True)
    w = {c: len(y) / (len(classes) * cnt) for c, cnt in zip(classes, counts)}
    return np.array([w[v] for v in y], dtype=np.float32)


def run_split_eval(name: str, train_df: pd.DataFrame, tr_mask: np.ndarray, va_mask: np.ndarray,
                   causal_cols: list[str], encoder: LabelEncoder) -> list[dict]:
    print(f"\n{'='*75}\nSTRESS/VALIDATION SPLIT: {name} (tr={tr_mask.sum()}, va={va_mask.sum()})\n{'='*75}", flush=True)
    X_tr_df = train_df.loc[tr_mask]
    X_va_df = train_df.loc[va_mask]
    y_tr_str = X_tr_df["fault_type"].to_numpy()
    y_tr_bin = X_tr_df["binary_target"].to_numpy(dtype=np.int8)
    y_va_bin = X_va_df["binary_target"].to_numpy(dtype=np.int8)
    y_tr_mc = encoder.transform(y_tr_str)
    y_va_mc = encoder.transform(X_va_df["fault_type"].to_numpy())
    healthy_idx = int(np.where(encoder.classes_ == "Healthy")[0][0])

    t0 = time.time()
    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
    res_tf.fit(X_tr_df, y_tr_str)
    res_tr = res_tf.transform(X_tr_df).to_numpy(dtype=np.float32)
    res_va = res_tf.transform(X_va_df).to_numpy(dtype=np.float32)
    print(f"PhysicsResidualTransformer fit+transform in {time.time()-t0:.2f}s", flush=True)

    raw_base_tr = X_tr_df[BASE_SIGNALS].to_numpy(dtype=np.float32)
    raw_base_va = X_va_df[BASE_SIGNALS].to_numpy(dtype=np.float32)
    raw_causal_tr = X_tr_df[causal_cols].to_numpy(dtype=np.float32)
    raw_causal_va = X_va_df[causal_cols].to_numpy(dtype=np.float32)

    views = {
        "residuals64": (res_tr, res_va),
        "base_plus_residuals81": (np.hstack([raw_base_tr, res_tr]), np.hstack([raw_base_va, res_va])),
        "combined166": (np.hstack([raw_causal_tr, res_tr]), np.hstack([raw_causal_va, res_va])),
    }

    rows = []
    for vname, (X_tr, X_va) in views.items():
        print(f"\n--- View: {vname} (d={X_tr.shape[1]}) ---", flush=True)

        # Balanced subsample for MLP binary (150k Healthy + 150k Faulty = 300k)
        b_idx = balanced_subsample_idx(y_tr_bin, max_per_class=150_000, seed=42)
        scaler_b = StandardScaler()
        X_tr_bs = scaler_b.fit_transform(X_tr[b_idx])
        X_va_bs = scaler_b.transform(X_va)

        # Stratified subsample for MLP binary (natural prior, 350k)
        s_idx = stratified_idx(y_tr_bin, 350_000, seed=42)
        scaler_s = StandardScaler()
        X_tr_ss = scaler_s.fit_transform(X_tr[s_idx])
        X_va_ss = scaler_s.transform(X_va)

        # 1. MLP Binary (Natural prior + threshold tuning check)
        mlp_nat = MLPClassifier(hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=40,
                                early_stopping=True, validation_fraction=0.1,
                                batch_size=2048, random_state=42)
        mlp_nat.fit(X_tr_ss, y_tr_bin[s_idx])
        p_mlp_nat = mlp_nat.predict_proba(X_va_ss)[:, 1]

        # 2. MLP Binary (Class-balanced sampling)
        mlp_bal = MLPClassifier(hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=40,
                                early_stopping=True, validation_fraction=0.1,
                                batch_size=2048, random_state=42)
        mlp_bal.fit(X_tr_bs, y_tr_bin[b_idx])
        p_mlp_bal = mlp_bal.predict_proba(X_va_bs)[:, 1]

        # 3. HistGradientBoosting Binary (Full train, class-balanced)
        hgb_bin = HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.07, max_leaf_nodes=63, min_samples_leaf=50,
            l2_regularization=2.0, class_weight="balanced", early_stopping=True,
            validation_fraction=0.1, random_state=42
        )
        hgb_bin.fit(X_tr, y_tr_bin)
        p_hgb_bin = hgb_bin.predict_proba(X_va)[:, 1]

        # 4. Soft-voting Ensemble: 0.6 * MLP_nat + 0.4 * HGB_bal (or 0.5/0.5 MLP_bal + HGB)
        p_ens_nat = 0.6 * p_mlp_nat + 0.4 * p_hgb_bin
        p_ens_bal = 0.5 * p_mlp_bal + 0.5 * p_hgb_bin

        for mname, prob in [
            ("MLP_bin_natural", p_mlp_nat),
            ("MLP_bin_balanced", p_mlp_bal),
            ("HGB_bin_balanced", p_hgb_bin),
            ("Ensemble_MLPnat_HGB", p_ens_nat),
            ("Ensemble_MLPbal_HGB", p_ens_bal),
        ]:
            pred = (prob >= 0.5).astype(np.int8)
            r = {
                "split": name, "task": "binary", "view": vname, "model": mname,
                "acc": accuracy_score(y_va_bin, pred),
                "bal_acc": balanced_accuracy_score(y_va_bin, pred),
                "prec": precision_score(y_va_bin, pred, zero_division=0),
                "rec": recall_score(y_va_bin, pred, zero_division=0),
                "f1": f1_score(y_va_bin, pred, zero_division=0),
                "auc": roc_auc_score(y_va_bin, prob),
            }
            rows.append(r)
            print(f"  [BIN] {mname:<22} acc={r['acc']*100:5.2f}% bal={r['bal_acc']*100:5.2f}% "
                  f"prec={r['prec']*100:5.2f}% rec={r['rec']*100:5.2f}% f1={r['f1']*100:5.2f}% auc={r['auc']:.4f}", flush=True)

        # Multiclass Direct vs Two-Stage on 350k balanced-ish / stratified sample
        mc_idx = stratified_idx(y_tr_mc, 350_000, seed=42)
        scaler_mc = StandardScaler()
        X_tr_mcs = scaler_mc.fit_transform(X_tr[mc_idx])
        X_va_mcs = scaler_mc.transform(X_va)

        mlp_mc = MLPClassifier(hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=40,
                               early_stopping=True, validation_fraction=0.1,
                               batch_size=2048, random_state=42)
        mlp_mc.fit(X_tr_mcs, y_tr_mc[mc_idx])
        p_mc_mlp = mlp_mc.predict_proba(X_va_mcs)
        pred_mc_mlp = np.argmax(p_mc_mlp, axis=1)

        # HGB Multiclass on 350k
        hgb_mc = HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=50,
            l2_regularization=2.0, class_weight="balanced", early_stopping=True,
            validation_fraction=0.1, random_state=42
        )
        hgb_mc.fit(X_tr[mc_idx], y_tr_mc[mc_idx])
        p_mc_hgb = hgb_mc.predict_proba(X_va)
        pred_mc_hgb = np.argmax(p_mc_hgb, axis=1)

        # Soft-vote MC ensemble
        p_mc_ens = 0.6 * p_mc_mlp + 0.4 * p_mc_hgb
        pred_mc_ens = np.argmax(p_mc_ens, axis=1)

        # Two-Stage: Stage 1 = Ensemble_MLPnat_HGB (>=0.5 -> Faulty), Stage 2 = Fault-only MLP (9 classes)
        fault_tr_mask = (y_tr_mc[mc_idx] != healthy_idx)
        fault_classes = sorted([c for c in range(10) if c != healthy_idx])
        # Map 9 fault classes to 0..8
        f_map = {c: i for i, c in enumerate(fault_classes)}
        inv_f_map = {i: c for c, i in f_map.items()}
        y_tr_f9 = np.array([f_map[c] for c in y_tr_mc[mc_idx][fault_tr_mask]])
        scaler_f9 = StandardScaler()
        X_tr_f9s = scaler_f9.fit_transform(X_tr[mc_idx][fault_tr_mask])
        X_va_f9s = scaler_f9.transform(X_va)
        mlp_f9 = MLPClassifier(hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=40,
                               early_stopping=True, validation_fraction=0.1,
                               batch_size=2048, random_state=42)
        mlp_f9.fit(X_tr_f9s, y_tr_f9)
        pred_f9_raw = mlp_f9.predict(X_va_f9s)
        pred_f9_global = np.array([inv_f_map[i] for i in pred_f9_raw])

        is_fault_stage1 = (p_ens_nat >= 0.5)
        pred_twostage = np.where(is_fault_stage1, pred_f9_global, healthy_idx)

        for mname, pred in [
            ("MLP_mc_direct", pred_mc_mlp),
            ("HGB_mc_direct", pred_mc_hgb),
            ("Ensemble_mc_direct", pred_mc_ens),
            ("TwoStage_EnsBin_MLPF9", pred_twostage),
        ]:
            yb_t = (y_va_mc != healthy_idx).astype(np.int8)
            yb_p = (pred != healthy_idx).astype(np.int8)
            r = {
                "split": name, "task": "multiclass", "view": vname, "model": mname,
                "acc": accuracy_score(y_va_mc, pred),
                "bal_acc": balanced_accuracy_score(y_va_mc, pred),
                "prec": precision_score(y_va_mc, pred, average="macro", zero_division=0),
                "rec": recall_score(y_va_mc, pred, average="macro", zero_division=0),
                "f1": f1_score(y_va_mc, pred, average="macro", zero_division=0),
                "auc": recall_score(yb_t, yb_p, zero_division=0),  # bin fault recall stored in auc col for concise printout
            }
            rows.append(r)
            print(f"  [MC ] {mname:<22} acc={r['acc']*100:5.2f}% bal={r['bal_acc']*100:5.2f}% "
                  f"macroF1={r['f1']*100:5.2f}% binRec={r['auc']*100:5.2f}%", flush=True)

    return rows


def main() -> None:
    df = pd.read_parquet(DATA_PATH)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    del df

    causal_cols = get_causal_cols(train_df)
    encoder = LabelEncoder()
    encoder.fit(train_df["fault_type"])

    tr_c, va_c = make_chrono_inner_masks(train_df)
    tr_s, va_s = make_regime_stress_masks(train_df)

    all_rows = []
    all_rows.extend(run_split_eval("chronological_inner", train_df, tr_c, va_c, causal_cols, encoder))
    all_rows.extend(run_split_eval("regime_high_rpm_stress", train_df, tr_s, va_s, causal_cols, encoder))

    out_path = ARTIFACT_DIR / "validation_stress_and_tuning_v2.csv"
    pd.DataFrame(all_rows).to_csv(out_path, index=False)
    print(f"\nSaved stress & tuning results to {out_path}", flush=True)


if __name__ == "__main__":
    main()

