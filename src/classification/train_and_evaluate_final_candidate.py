"""AutoGuard AI V2 - Phase 4: Final Candidate Training & Untouched Test Evaluation.

Trains the winning architecture selected strictly from validation (Phase 3):
- Two-Stage Cascaded Architecture (Binary Gate -> 9-Class Fault Isolator)
- Gating threshold: tau = 0.40 (selected strictly on validation)
- Fitted on full train_df (1,257,768 rows)
- Evaluated EXACTLY ONCE on untouched test_df (314,475 rows)

Saves:
- Model artifact: models/experimental/autoguard_experimental_multiclass_v3.joblib
- Evaluation metrics: artifacts/phase4_final_test_evaluation.json
- Comparison against the 77.60% baseline
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from preprocessing.physics_residuals_v2 import BASE_SIGNALS, PhysicsResidualTransformer

DATA_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"
ARTIFACT_DIR = ROOT / "artifacts"
EXPERIMENTAL_MODEL_DIR = ROOT / "models" / "experimental"
EXPERIMENTAL_MODEL_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class TwoStageCascadedClassifier:
    """Two-Stage Cascaded Classifier: Binary Health Gating -> 9-Class Fault Isolation."""
    binary_model: Any
    fault_isolator: Any
    scaler_bin: StandardScaler
    scaler_f9: StandardScaler
    residual_transformer: PhysicsResidualTransformer
    causal_feature_names: list[str]
    classes: list[str]
    healthy_idx: int
    fault_classes: list[int]
    f9_map: dict[int, int]
    inv_f9_map: dict[int, int]
    threshold: float = 0.40

    def predict_from_features(self, X_causal: np.ndarray, df_for_res: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Predicts class labels and probability matrix from raw causal features and dataframe."""
        res = self.residual_transformer.transform(df_for_res).to_numpy(dtype=np.float32)
        X_comb = np.hstack([X_causal, res])

        X_bin_s = self.scaler_bin.transform(X_comb)
        p_fault = self.binary_model.predict_proba(X_bin_s)[:, 1]

        X_f9_s = self.scaler_f9.transform(X_comb)
        p_f9 = self.fault_isolator.predict_proba(X_f9_s)
        pred_f9_idx = np.argmax(p_f9, axis=1)
        pred_f9_global = np.array([self.inv_f9_map[i] for i in pred_f9_idx])

        # Stage 1 gating: if p_fault >= threshold -> fault; else Healthy
        final_preds = np.where(p_fault >= self.threshold, pred_f9_global, self.healthy_idx)

        # Composite probabilities
        p_composite = np.zeros((len(X_comb), len(self.classes)), dtype=np.float32)
        p_composite[:, self.healthy_idx] = 1.0 - p_fault
        for local_f_idx, global_cls_idx in self.inv_f9_map.items():
            p_composite[:, global_cls_idx] = p_fault * p_f9[:, local_f_idx]

        return final_preds, p_composite


def get_causal_cols(df: pd.DataFrame) -> list[str]:
    meta = {"flag", "drive_cycle", "recording_id", "split", "fault_type", "binary_target"}
    return [c for c in df.columns if c not in meta]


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


def main() -> None:
    print("=" * 80)
    print("PHASE 4: FINAL MODEL TRAINING & EVALUATION ON UNTOUCHED TEST SET")
    print("=" * 80)

    print("Loading engine_features_v2.parquet...", flush=True)
    df = pd.read_parquet(DATA_PATH)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    test_df = df[df["split"] == "test"].reset_index(drop=True)
    del df

    causal_cols = get_causal_cols(train_df)
    encoder = LabelEncoder()
    y_train_mc = encoder.fit_transform(train_df["fault_type"])
    y_test_mc = encoder.transform(test_df["fault_type"])
    classes = encoder.classes_.tolist()
    healthy_idx = int(np.where(encoder.classes_ == "Healthy")[0][0])

    y_train_bin = (train_df["fault_type"] != "Healthy").to_numpy(dtype=np.int8)
    y_test_bin = (test_df["fault_type"] != "Healthy").to_numpy(dtype=np.int8)

    print(f"Full Train Set: {len(train_df):,} rows")
    print(f"Untouched Test Set: {len(test_df):,} rows")
    print(f"Classes ({len(classes)}): {classes}")

    # 1. Physics Residual Transformer on Full Train Healthy rows
    print("\n[Step 1] Fitting PhysicsResidualTransformer on Full Train Healthy rows...", flush=True)
    t0 = time.time()
    res_tf = PhysicsResidualTransformer(alpha_op=10.0, alpha_xs=10.0, max_fit_rows=250_000)
    res_tf.fit(train_df, train_df["fault_type"].to_numpy())
    res_train = res_tf.transform(train_df).to_numpy(dtype=np.float32)
    res_test = res_tf.transform(test_df).to_numpy(dtype=np.float32)
    print(f"Physics residuals computed in {time.time()-t0:.2f}s")

    raw_causal_train = train_df[causal_cols].to_numpy(dtype=np.float32)
    raw_causal_test = test_df[causal_cols].to_numpy(dtype=np.float32)

    X_train_comb = np.hstack([raw_causal_train, res_train])
    X_test_comb = np.hstack([raw_causal_test, res_test])
    print(f"Combined features shape: Train {X_train_comb.shape}, Test {X_test_comb.shape}")

    # 2. Stage 1: Binary Health Gating Classifier
    # Balanced 1:1 Healthy vs Faulty (150k healthy + 150k faulty = 300k)
    print("\n[Step 2] Training Stage 1: Binary Classifier (1:1 balanced, MLP 128, 64)...", flush=True)
    t_b0 = time.time()
    b_idx = balanced_subsample_idx(y_train_bin, max_per_class=150_000, seed=42)
    scaler_bin = StandardScaler()
    X_tr_bin_s = scaler_bin.fit_transform(X_train_comb[b_idx])
    X_te_bin_s = scaler_bin.transform(X_test_comb)

    mlp_bin = MLPClassifier(
        hidden_layer_sizes=(128, 64), alpha=1e-3, max_iter=60,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_bin.fit(X_tr_bin_s, y_train_bin[b_idx])
    t_bin_fit = time.time() - t_b0
    print(f"Stage 1 Binary trained in {t_bin_fit:.2f}s")

    # 3. Stage 2: 9-Class Fault Isolator trained strictly on Faulty rows
    print("\n[Step 3] Training Stage 2: 9-Class Fault Isolator (Fault-only, MLP 192, 96)...", flush=True)
    t_f0 = time.time()
    fault_mask_tr = (y_train_mc != healthy_idx)
    fault_classes = sorted([c for c in range(len(classes)) if c != healthy_idx])
    f9_map = {c: i for i, c in enumerate(fault_classes)}
    inv_f9_map = {i: c for c, i in f9_map.items()}

    y_tr_f9 = np.array([f9_map[c] for c in y_train_mc[fault_mask_tr]])
    # Subsample 450k balanced/stratified faulty rows (50,000 per fault class x 9 classes)
    idx_f9 = balanced_subsample_idx(y_tr_f9, max_per_class=50_000, seed=42)

    scaler_f9 = StandardScaler()
    X_tr_f9_s = scaler_f9.fit_transform(X_train_comb[fault_mask_tr][idx_f9])
    X_te_f9_s = scaler_f9.transform(X_test_comb)

    mlp_f9 = MLPClassifier(
        hidden_layer_sizes=(192, 96), alpha=1e-3, max_iter=60,
        early_stopping=True, validation_fraction=0.1, batch_size=2048, random_state=42
    )
    mlp_f9.fit(X_tr_f9_s, y_tr_f9[idx_f9])
    t_f9_fit = time.time() - t_f0
    print(f"Stage 2 Fault Isolator trained in {t_f9_fit:.2f}s")

    # Assemble Model Pipeline Object
    gate_threshold = 0.40  # Determined strictly in validation experiments
    model = TwoStageCascadedClassifier(
        binary_model=mlp_bin,
        fault_isolator=mlp_f9,
        scaler_bin=scaler_bin,
        scaler_f9=scaler_f9,
        residual_transformer=res_tf,
        causal_feature_names=causal_cols,
        classes=classes,
        healthy_idx=healthy_idx,
        fault_classes=fault_classes,
        f9_map=f9_map,
        inv_f9_map=inv_f9_map,
        threshold=gate_threshold,
    )

    # 4. Save Experimental Candidate Artifact
    exp_model_path = EXPERIMENTAL_MODEL_DIR / "autoguard_experimental_multiclass_v3.joblib"
    joblib.dump(model, exp_model_path, compress=3)
    print(f"\nSaved experimental model candidate to: {exp_model_path}", flush=True)

    # 5. Evaluate EXACTLY ONCE on Untouched Test Set
    print("\n[Step 4] Evaluating ONCE on Untouched Test Set (314,475 samples)...", flush=True)
    t_inf_start = time.time()
    p_fault_test = mlp_bin.predict_proba(X_te_bin_s)[:, 1]
    p_f9_test = mlp_f9.predict_proba(X_te_f9_s)
    pred_f9_idx = np.argmax(p_f9_test, axis=1)
    pred_f9_global = np.array([inv_f9_map[i] for i in pred_f9_idx])

    final_test_pred = np.where(p_fault_test >= gate_threshold, pred_f9_global, healthy_idx)
    total_inf_time = time.time() - t_inf_start
    inf_ms_per_sample = (total_inf_time / len(test_df)) * 1000

    # Metrics
    test_acc = float(accuracy_score(y_test_mc, final_test_pred))
    test_bal_acc = float(balanced_accuracy_score(y_test_mc, final_test_pred))
    test_macro_prec = float(precision_score(y_test_mc, final_test_pred, average="macro", zero_division=0))
    test_macro_rec = float(recall_score(y_test_mc, final_test_pred, average="macro", zero_division=0))
    test_macro_f1 = float(f1_score(y_test_mc, final_test_pred, average="macro", zero_division=0))

    cm = confusion_matrix(y_test_mc, final_test_pred, labels=np.arange(len(classes)))

    # Binary equivalent
    y_test_bin_pred = (final_test_pred != healthy_idx).astype(np.int8)
    bin_acc = float(accuracy_score(y_test_bin, y_test_bin_pred))
    bin_fault_prec = float(precision_score(y_test_bin, y_test_bin_pred, zero_division=0))
    bin_fault_rec = float(recall_score(y_test_bin, y_test_bin_pred, zero_division=0))
    bin_fault_f1 = float(f1_score(y_test_bin, y_test_bin_pred, zero_division=0))

    # Per-class metrics
    per_class_results = {}
    for i, cname in enumerate(classes):
        tp = cm[i, i]
        fn = cm[i, :].sum() - tp
        fp = cm[:, i].sum() - tp
        support = int(cm[i, :].sum())
        prec = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        rec = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1_c = float(2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class_results[cname] = {
            "precision": prec,
            "recall": rec,
            "f1": f1_c,
            "support": support,
        }

    # Baseline comparison (77.60%)
    baseline_acc = 0.7759599332220367
    baseline_bal = 0.740804247915498
    baseline_f1 = 0.7802959740958298

    summary = {
        "model": "Two-Stage Cascaded Classifier (Binary MLP 128,64 + Fault Isolator MLP 192,96)",
        "feature_set": "combined166 (102 causal + 64 Healthy-only physics residuals)",
        "gating_threshold": gate_threshold,
        "test_rows": len(test_df),
        "test_accuracy": test_acc,
        "balanced_accuracy": test_bal_acc,
        "macro_precision": test_macro_prec,
        "macro_recall": test_macro_rec,
        "macro_f1": test_macro_f1,
        "binary_equiv_accuracy": bin_acc,
        "binary_equiv_fault_precision": bin_fault_prec,
        "binary_equiv_fault_recall": bin_fault_rec,
        "binary_equiv_fault_f1": bin_fault_f1,
        "inference_ms_per_sample": inf_ms_per_sample,
        "total_train_time_sec": t_bin_fit + t_f9_fit,
        "classes": classes,
        "per_class": per_class_results,
        "confusion_matrix": cm.tolist(),
        "baseline_comparison": {
            "baseline_accuracy": baseline_acc,
            "candidate_accuracy": test_acc,
            "accuracy_delta": test_acc - baseline_acc,
            "baseline_balanced_accuracy": baseline_bal,
            "candidate_balanced_accuracy": test_bal_acc,
            "balanced_accuracy_delta": test_bal_acc - baseline_bal,
            "baseline_macro_f1": baseline_f1,
            "candidate_macro_f1": test_macro_f1,
            "macro_f1_delta": test_macro_f1 - baseline_f1,
            "target_85_achieved": bool(test_acc > 0.85),
        },
    }

    out_json = ARTIFACT_DIR / "phase4_final_test_evaluation.json"
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nFinal evaluation saved to: {out_json}", flush=True)

    # Print Full Comparative Table
    print("\n" + "=" * 80)
    print("PHASE 4: FINAL TEST EVALUATION RESULTS VS 77.60% BASELINE")
    print("=" * 80)
    print(f"Untouched Test Samples:    {len(test_df):,}")
    print(f"Candidate Test Accuracy:   {test_acc*100:6.2f}% (Baseline: {baseline_acc*100:5.2f}% | Delta: {(test_acc-baseline_acc)*100:+5.2f}%)")
    print(f"Balanced Accuracy:         {test_bal_acc*100:6.2f}% (Baseline: {baseline_bal*100:5.2f}% | Delta: {(test_bal_acc-baseline_bal)*100:+5.2f}%)")
    print(f"Macro F1 Score:            {test_macro_f1*100:6.2f}% (Baseline: {baseline_f1*100:5.2f}% | Delta: {(test_macro_f1-baseline_f1)*100:+5.2f}%)")
    print(f"Binary-Equiv Fault Recall: {bin_fault_rec*100:6.2f}% (Baseline: 79.59% | Delta: {(bin_fault_rec-0.7959)*100:+5.2f}%)")
    print(f"Inference Latency:         {inf_ms_per_sample:6.3f} ms / sample")
    print(f"Target > 85.0% Achieved:   {'YES' if test_acc > 0.85 else 'NO'}")

    print("\n--- PER-CLASS PERFORMANCE ---")
    print(f"{'CLASS':<16} {'PRECISION':<12} {'RECALL':<12} {'F1-SCORE':<12} {'SUPPORT':<10}")
    print("-" * 62)
    for cname, pvals in per_class_results.items():
        print(f"{cname:<16} {pvals['precision']*100:6.2f}%      {pvals['recall']*100:6.2f}%      {pvals['f1']*100:6.2f}%      {pvals['support']:,}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
