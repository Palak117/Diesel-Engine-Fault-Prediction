"""AutoGuard AI - Importable Version 2 Inference Pipeline Wrapper.

Combines:
1. Input schema & range checks (with out-of-range warnings based on training quantiles).
2. ExPrs duplicate tolerance (drops ExPrs if caller passes 18 raw signals).
3. Causal rolling & difference feature generation (handles both single-row
   snapshots and ordered time-series batches).
4. PhysicsResidualTransformer (fit on Healthy training data only).
5. StandardScaler + trained supervised classifier.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from preprocessing.feature_engineering_v2 import SIGNALS, compute_causal_features
from preprocessing.physics_residuals_v2 import PhysicsResidualTransformer

MAINTENANCE_RECOMMENDATIONS = {
    "Healthy": "No fault detected. Continue normal scheduled maintenance and sensor monitoring.",
    "MAFLowDrift_70": "Severe MAF sensor low-drift (~70% reading). Inspect/clean or replace Mass Air Flow sensor and check intake air leaks.",
    "MAFLowDrift_80": "Moderate MAF sensor low-drift (~80% reading). Schedule MAF sensor calibration/replacement and verify intake air filter.",
    "MAFLowDrift_90": "Mild MAF sensor low-drift (~90% reading). Monitor MAF vs MAP airflow consistency at next service.",
    "MAPLowDrift_70": "Severe MAP sensor low-drift (~70% reading). Inspect Manifold Absolute Pressure sensor, boost piping, and turbocharger pressure control.",
    "MAPLowDrift_80": "Moderate MAP sensor low-drift (~80% reading). Check MAP sensor wiring/calibration and inspect intake manifold boost leaks.",
    "MAPLowDrift_90": "Mild MAP sensor low-drift (~90% reading). Monitor boost pressure sensor consistency under load.",
    "EGVClog_10": "Severe EGR valve restriction/clogging (10% effective flow). Inspect, clean, or replace EGR valve and EGR cooler passages.",
    "EGVClog_20": "Moderate EGR valve clogging (20% effective flow). Schedule EGR valve deposit cleaning and verify valve actuator response.",
    "EGVClog_30": "Early/mild EGR valve clogging (30% effective flow). Monitor EGR temperature/NOx balance and plan preventive EGR service.",
}


@dataclass
class AutoGuardPredictorV2:
    """Self-contained v2 inference pipeline for binary or multiclass prediction."""

    task: str  # "binary" or "multiclass"
    residual_transformer: PhysicsResidualTransformer
    scaler: Any
    classifier: Any
    feature_names: list[str]
    causal_feature_names: list[str]
    train_bounds: dict[str, tuple[float, float]] = field(default_factory=dict)
    label_encoder: Any = None
    threshold: float = 0.5

    def _prepare_dataframe(self, df_raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
        df = df_raw.copy()
        if "ExPrs" in df.columns and "PrsEGR" in df.columns:
            df = df.drop(columns=["ExPrs"])

        missing = [c for c in SIGNALS if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required sensor columns: {missing}")

        # Clean subnormal float32 noise in EGR_position_desired
        egr = df["EGR_position_desired"].to_numpy(dtype=np.float64)
        egr = np.where((egr > 0.0) & (egr < 1e-6), 0.0, egr)
        df["EGR_position_desired"] = egr

        for col in SIGNALS:
            df[col] = df[col].astype(np.float32)

        if not np.isfinite(df[SIGNALS].to_numpy()).all():
            raise ValueError("Input sensor readings contain NaN or infinite values.")

        # Check out-of-range warnings against training min/max
        warnings_list: list[str] = []
        for col, (lo, hi) in self.train_bounds.items():
            if col in df.columns:
                cmin = float(df[col].min())
                cmax = float(df[col].max())
                if cmin < lo or cmax > hi:
                    warnings_list.append(
                        f"{col} outside training range [{lo:.3f}, {hi:.3f}] (observed [{cmin:.3f}, {cmax:.3f}])"
                    )

        # Compute causal features if not already present
        if not all(c in df.columns for c in self.causal_feature_names):
            df = compute_causal_features(df, group_cols=None)

        return df, warnings_list

    def transform_features(self, df_raw: pd.DataFrame) -> tuple[np.ndarray, pd.DataFrame, list[str]]:
        df_prep, warnings_list = self._prepare_dataframe(df_raw)
        res_df = self.residual_transformer.transform(df_prep)
        combined_df = pd.concat([df_prep[self.causal_feature_names], res_df], axis=1)
        X = combined_df[self.feature_names].to_numpy(dtype=np.float32)
        return self.scaler.transform(X), res_df, warnings_list

    def predict_proba_from_prepared(self, X_prepared_scaled: np.ndarray) -> np.ndarray:
        return self.classifier.predict_proba(X_prepared_scaled)

    def predict_with_details(self, df_raw: pd.DataFrame) -> list[dict[str, Any]]:
        X_scaled, res_df, warnings_list = self.transform_features(df_raw)
        probs = self.classifier.predict_proba(X_scaled)
        xs_cols = [c for c in res_df.columns if c.startswith("xs_res_") and not c.endswith("_rm10") and not c.endswith("norm")]

        outputs = []
        for i in range(len(df_raw)):
            if self.task == "binary":
                fault_prob = float(probs[i, 1])
                pred_label = "Faulty" if fault_prob >= self.threshold else "Healthy"
                confidence = fault_prob if pred_label == "Faulty" else (1.0 - fault_prob)
                rec_key = "Healthy" if pred_label == "Healthy" else "MAFLowDrift_90"
                recommendation = (
                    MAINTENANCE_RECOMMENDATIONS["Healthy"]
                    if pred_label == "Healthy"
                    else "Engine fault detected. Run multiclass fault diagnosis and inspect top deviating sensors."
                )
            else:
                pred_idx = int(np.argmax(probs[i]))
                pred_label = str(self.label_encoder.inverse_transform([pred_idx])[0])
                confidence = float(probs[i, pred_idx])
                fault_prob = float(1.0 - probs[i, int(np.where(self.label_encoder.classes_ == "Healthy")[0][0])])
                recommendation = MAINTENANCE_RECOMMENDATIONS.get(pred_label, "Inspect engine sensors.")

            # Top 3 cross-sensor residual deviations for explainability
            row_res = res_df.iloc[i][xs_cols]
            top_sensors = (
                row_res.abs().sort_values(ascending=False).head(3).index.tolist()
            )
            top_deviations = {
                s.replace("xs_res_", ""): round(float(row_res[s]), 3)
                for s in top_sensors
            }

            outputs.append({
                "condition": "Healthy" if pred_label == "Healthy" else "Faulty",
                "predicted_label": pred_label,
                "confidence": round(confidence, 4),
                "fault_probability": round(fault_prob, 4),
                "top_sensor_residuals_z": top_deviations,
                "maintenance_recommendation": recommendation,
                "range_warnings": warnings_list,
            })
        return outputs

