"""AutoGuard AI V2 - Multi-Horizon Supervised Sensor Forecasting Pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from preprocessing.feature_engineering_v2 import SIGNALS, compute_causal_features


MIN_FORECAST_HISTORY = 5
RECOMMENDED_FORECAST_HISTORY = 5
STRICT_FORECAST_HISTORY = 5
SUPPORTED_HORIZONS = (1, 3, 5, 10)


def build_forecast_feature_matrix(
    df: pd.DataFrame,
    group_cols: tuple[str, ...] | None = ("recording_id", "split"),
) -> tuple[np.ndarray, np.ndarray]:
    """Build causal feature matrix (170 features) + valid-lag boolean mask.

    Features per signal (17 signals * 10 = 170):
      - current value (t)
      - lags t-1, t-2, t-4, t-9
      - causal diff, roll_mean_5, roll_std_5, roll_mean_10, roll_std_10
    """
    has_causal = all(f"{c}_roll_mean_10" in df.columns for c in SIGNALS)
    work = df if has_causal else compute_causal_features(df, group_cols=group_cols)

    use_groups = group_cols is not None and all(c in work.columns for c in group_cols)
    blocks: list[np.ndarray] = [work[SIGNALS].to_numpy(dtype=np.float32)]

    if use_groups:
        g = work.groupby(list(group_cols), sort=False)
        ranks = g.cumcount().to_numpy()
        valid_lags = ranks >= (RECOMMENDED_FORECAST_HISTORY - 1)
        for lag in (1, 2, 4, 9):
            arr = np.column_stack([
                g[col].shift(lag).bfill().fillna(work[col]).to_numpy(dtype=np.float32)
                for col in SIGNALS
            ])
            blocks.append(arr)
    else:
        valid_lags = np.arange(len(work)) >= (RECOMMENDED_FORECAST_HISTORY - 1)
        for lag in (1, 2, 4, 9):
            arr = np.column_stack([
                work[col].shift(lag).bfill().fillna(float(work[col].iloc[0])).to_numpy(dtype=np.float32)
                for col in SIGNALS
            ])
            blocks.append(arr)

    for suffix in ("_diff", "_roll_mean_5", "_roll_std_5", "_roll_mean_10", "_roll_std_10"):
        blocks.append(work[[f"{col}{suffix}" for col in SIGNALS]].to_numpy(dtype=np.float32))

    return np.hstack(blocks).astype(np.float32), valid_lags


@dataclass
class SensorForecasterV2:
    """Supervised short-horizon forecaster for all 17 diesel engine signals."""

    horizons: tuple[int, ...] = SUPPORTED_HORIZONS
    signal_names: list[str] = field(default_factory=lambda: list(SIGNALS))
    scalers: dict[int, Any] = field(default_factory=dict)
    models: dict[int, Any] = field(default_factory=dict)
    metrics_by_horizon: dict[int, dict[str, Any]] = field(default_factory=dict)
    min_history_steps: int = MIN_FORECAST_HISTORY
    recommended_history_steps: int = RECOMMENDED_FORECAST_HISTORY

    def forecast_from_sequence(self, df_seq: pd.DataFrame) -> dict[str, Any]:
        """Forecast future sensor trajectories from an ordered sensor history."""
        if len(df_seq) < self.min_history_steps:
            raise ValueError(
                f"At least {self.min_history_steps} consecutive historical readings are required "
                f"for forecasting; received {len(df_seq)}."
            )

        work = df_seq.copy().reset_index(drop=True)
        if "ExPrs" in work.columns and "PrsEGR" in work.columns:
            work = work.drop(columns=["ExPrs"])

        missing = [c for c in self.signal_names if c not in work.columns]
        if missing:
            raise ValueError(f"Missing required sensor columns for forecasting: {missing}")

        egr = work["EGR_position_desired"].to_numpy(dtype=np.float64)
        egr = np.where((egr > 0.0) & (egr < 1e-6), 0.0, egr)
        work["EGR_position_desired"] = egr
        for col in self.signal_names:
            work[col] = work[col].astype(np.float32)

        if not np.isfinite(work[self.signal_names].to_numpy()).all():
            raise ValueError("Forecast input sequence contains NaN or infinite values.")

        # Enforce strict 5-reading historical window: select exactly the latest 5 valid readings
        if len(work) > STRICT_FORECAST_HISTORY:
            work = work.iloc[-STRICT_FORECAST_HISTORY:].reset_index(drop=True)

        X_seq, _ = build_forecast_feature_matrix(work, group_cols=None)
        x_latest = X_seq[[-1]]
        current_vals = work[self.signal_names].iloc[-1].to_dict()

        warnings_list: list[str] = []

        horizon_predictions: dict[int, dict[str, float]] = {}
        predicted_frames: list[dict[str, float]] = []

        for h in self.horizons:
            x_s = self.scalers[h].transform(x_latest)
            y_pred = self.models[h].predict(x_s)[0]
            # Clamp EGR_position_desired to physical range [0.0, 75.0]
            step_dict: dict[str, float] = {}
            for idx, col in enumerate(self.signal_names):
                val = float(y_pred[idx])
                if col == "EGR_position_desired":
                    val = float(np.clip(val, 0.0, 75.0))
                step_dict[col] = val
            horizon_predictions[int(h)] = step_dict
            predicted_frames.append({"horizon_step": int(h), **step_dict})

        return {
            "history_rows_used": int(len(df_seq)),
            "current_values": {k: float(v) for k, v in current_vals.items()},
            "horizons": [int(h) for h in self.horizons],
            "forecasts": predicted_frames,
            "warnings": warnings_list,
        }

