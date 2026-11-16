"""AutoGuard AI - Physics-Informed Healthy Baseline Residual Transformer (V2).

Fits linear/polynomial Ridge regression baselines STRICTLY on Healthy rows
within the provided training fold (`y == 'Healthy'` or `y == 0`), preventing any
test or validation leakage.

Two complementary residual families are computed:
1. Operating-point residuals (`op_res_<sig>`):
   Signal deviation from the Healthy baseline predicted solely from engine
   operating point (EngRPM, EngTq, polynomial degree-2 + first differences).
   Removes drive-cycle / motorway operating-regime drift.
2. Cross-sensor consistency residuals (`xs_res_<sig>`):
   Leave-one-sensor-out prediction of each of the 15 non-(RPM, Tq) signals from
   the other 16 base signals. Captures multiplicative sensor drifts (MAF, MAP)
   and gas-exchange mismatches (EGR valve clogging) across all RPM/load regimes.

Residuals are normalized by the Healthy training-fold residual standard
deviation so all signals (including unscaled EGR_position_desired) sit on a
comparable residual z-score scale. Applying the same linear weights to
`*_roll_mean_10` features produces smoothed 10-step residuals without crossing
recording or split boundaries.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.linear_model import Ridge
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

BASE_SIGNALS = [
    "TempEGR", "HPCInPrs", "EngRPM",
    "CACOutTemp", "MAF", "EngTq", "O2concEx",
    "TempCoEGR", "ExTemp", "InThrPos", "NOxconcEx",
    "PrsEGR", "HPCOutTemp", "InTemp", "LPTOutTemp",
    "MAP", "EGR_position_desired",
]

OP_CORE_COLS = ["EngRPM", "EngTq"]
TARGET_SIGNALS = [c for c in BASE_SIGNALS if c not in OP_CORE_COLS]


class PhysicsResidualTransformer(BaseEstimator, TransformerMixin):
    """Fit Healthy-only baseline models and generate normalized physics residuals."""

    def __init__(self, alpha_op: float = 10.0, alpha_xs: float = 10.0, max_fit_rows: int = 250_000):
        self.alpha_op = alpha_op
        self.alpha_xs = alpha_xs
        self.max_fit_rows = max_fit_rows

    def _build_op_matrix(self, X: pd.DataFrame, suffix: str = "") -> np.ndarray:
        rpm = X[f"EngRPM{suffix}"].to_numpy(dtype=np.float64)
        tq = X[f"EngTq{suffix}"].to_numpy(dtype=np.float64)
        if suffix == "" and "EngRPM_diff" in X.columns and "EngTq_diff" in X.columns:
            drpm = X["EngRPM_diff"].to_numpy(dtype=np.float64)
            dtq = X["EngTq_diff"].to_numpy(dtype=np.float64)
        else:
            drpm = np.zeros_like(rpm)
            dtq = np.zeros_like(tq)
        core = np.column_stack([rpm, tq])
        poly = self.poly_.transform(core)  # [1, rpm, tq, rpm^2, rpm*tq, tq^2] (include_bias=False -> 5 cols)
        return np.column_stack([poly, drpm, dtq])

    def fit(self, X: pd.DataFrame, y) -> "PhysicsResidualTransformer":
        y_arr = np.asarray(y)
        if y_arr.dtype.kind in ("U", "S", "O"):
            healthy_mask = (y_arr == "Healthy")
        else:
            healthy_mask = (y_arr == 0)

        n_healthy = int(healthy_mask.sum())
        if n_healthy < 100:
            raise ValueError(f"Insufficient Healthy rows to fit residual baselines: {n_healthy}")

        X_h = X.loc[healthy_mask]
        if self.max_fit_rows and len(X_h) > self.max_fit_rows:
            X_h = X_h.sample(n=self.max_fit_rows, random_state=42)

        # 1. Fit operating-point baseline models (degree-2 poly on EngRPM, EngTq + diffs)
        self.poly_ = PolynomialFeatures(degree=2, include_bias=False)
        self.poly_.fit(X_h[OP_CORE_COLS].to_numpy(dtype=np.float64))
        op_raw = self._build_op_matrix(X_h, suffix="")
        self.op_scaler_ = StandardScaler()
        op_scaled = self.op_scaler_.fit_transform(op_raw)

        self.op_models_ = {}
        self.op_res_std_ = {}
        for col in TARGET_SIGNALS:
            y_sig = X_h[col].to_numpy(dtype=np.float64)
            reg = Ridge(alpha=self.alpha_op, random_state=42)
            reg.fit(op_scaled, y_sig)
            res = y_sig - reg.predict(op_scaled)
            std = float(np.std(res))
            self.op_models_[col] = reg
            self.op_res_std_[col] = std if std > 1e-6 else 1.0

        # 2. Fit cross-sensor leave-one-out consistency models
        base_mat = X_h[BASE_SIGNALS].to_numpy(dtype=np.float64)
        self.xs_scalers_ = {}
        self.xs_models_ = {}
        self.xs_res_std_ = {}

        col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
        for col in TARGET_SIGNALS:
            pred_indices = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
            X_pred = base_mat[:, pred_indices]
            y_sig = base_mat[:, col_to_idx[col]]
            scaler = StandardScaler()
            X_pred_s = scaler.fit_transform(X_pred)
            reg = Ridge(alpha=self.alpha_xs, random_state=42)
            reg.fit(X_pred_s, y_sig)
            res = y_sig - reg.predict(X_pred_s)
            std = float(np.std(res))
            self.xs_scalers_[col] = scaler
            self.xs_models_[col] = reg
            self.xs_res_std_[col] = std if std > 1e-6 else 1.0

        self.has_rm10_ = all(f"{c}_roll_mean_10" in X.columns for c in BASE_SIGNALS)
        self.feature_names_out_ = self._build_feature_names(include_rm10=self.has_rm10_)
        return self

    def _build_feature_names(self, include_rm10: bool) -> list[str]:
        names = [f"op_res_{c}" for c in TARGET_SIGNALS]
        names += [f"xs_res_{c}" for c in TARGET_SIGNALS]
        names += ["op_res_l2_norm", "xs_res_l2_norm"]
        if include_rm10:
            names += [f"op_res_{c}_rm10" for c in TARGET_SIGNALS]
            names += [f"xs_res_{c}_rm10" for c in TARGET_SIGNALS]
            names += ["op_res_rm10_l2_norm", "xs_res_rm10_l2_norm"]
        return names

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = {}

        # Operating-point residuals (instantaneous)
        op_scaled = self.op_scaler_.transform(self._build_op_matrix(X, suffix=""))
        op_res_list = []
        for col in TARGET_SIGNALS:
            pred = self.op_models_[col].predict(op_scaled)
            r = ((X[col].to_numpy(dtype=np.float64) - pred) / self.op_res_std_[col]).astype(np.float32)
            out[f"op_res_{col}"] = r
            op_res_list.append(r)

        # Cross-sensor residuals (instantaneous)
        base_mat = X[BASE_SIGNALS].to_numpy(dtype=np.float64)
        col_to_idx = {c: i for i, c in enumerate(BASE_SIGNALS)}
        xs_res_list = []
        for col in TARGET_SIGNALS:
            pred_indices = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
            X_pred_s = self.xs_scalers_[col].transform(base_mat[:, pred_indices])
            pred = self.xs_models_[col].predict(X_pred_s)
            r = ((base_mat[:, col_to_idx[col]] - pred) / self.xs_res_std_[col]).astype(np.float32)
            out[f"xs_res_{col}"] = r
            xs_res_list.append(r)

        out["op_res_l2_norm"] = np.sqrt(np.mean(np.square(np.column_stack(op_res_list)), axis=1)).astype(np.float32)
        out["xs_res_l2_norm"] = np.sqrt(np.mean(np.square(np.column_stack(xs_res_list)), axis=1)).astype(np.float32)

        # Smoothed 10-step causal residuals if roll_mean_10 columns exist
        if self.has_rm10_ and all(f"{c}_roll_mean_10" in X.columns for c in BASE_SIGNALS):
            op_rm10_scaled = self.op_scaler_.transform(self._build_op_matrix(X, suffix="_roll_mean_10"))
            op_rm10_list = []
            for col in TARGET_SIGNALS:
                pred = self.op_models_[col].predict(op_rm10_scaled)
                r = ((X[f"{col}_roll_mean_10"].to_numpy(dtype=np.float64) - pred) / self.op_res_std_[col]).astype(np.float32)
                out[f"op_res_{col}_rm10"] = r
                op_rm10_list.append(r)

            rm10_mat = X[[f"{c}_roll_mean_10" for c in BASE_SIGNALS]].to_numpy(dtype=np.float64)
            xs_rm10_list = []
            for col in TARGET_SIGNALS:
                pred_indices = [col_to_idx[c] for c in BASE_SIGNALS if c != col]
                X_pred_s = self.xs_scalers_[col].transform(rm10_mat[:, pred_indices])
                pred = self.xs_models_[col].predict(X_pred_s)
                r = ((rm10_mat[:, col_to_idx[col]] - pred) / self.xs_res_std_[col]).astype(np.float32)
                out[f"xs_res_{col}_rm10"] = r
                xs_rm10_list.append(r)

            out["op_res_rm10_l2_norm"] = np.sqrt(np.mean(np.square(np.column_stack(op_rm10_list)), axis=1)).astype(np.float32)
            out["xs_res_rm10_l2_norm"] = np.sqrt(np.mean(np.square(np.column_stack(xs_rm10_list)), axis=1)).astype(np.float32)

        return pd.DataFrame(out, index=X.index)

    def get_feature_names_out(self, input_features=None) -> list[str]:
        return list(self.feature_names_out_)

