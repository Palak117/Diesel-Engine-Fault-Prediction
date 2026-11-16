"""AutoGuard AI - Version 2 Causal Feature Engineering Pipeline.

Fixes v1 feature engineering issues:
1. Uses only the 17 unique base signals (ExPrs dropped in clean_data_v2.py).
2. Computes causal rolling means, rolling stds (windows 5 and 10), and first
   differences grouped strictly by (recording_id, split) so NO rolling or
   difference window ever crosses a recording boundary OR the train/test split
   boundary.
3. Validates boundary conditions mathematically at every segment start.
"""

from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INPUT_PATH = ROOT / "data" / "processed" / "engine_data_prepared_v2.parquet"
OUTPUT_PATH = ROOT / "data" / "processed" / "engine_features_v2.parquet"

SIGNALS = [
    "TempEGR", "HPCInPrs", "EngRPM",
    "CACOutTemp", "MAF", "EngTq", "O2concEx",
    "TempCoEGR", "ExTemp", "InThrPos", "NOxconcEx",
    "PrsEGR", "HPCOutTemp", "InTemp", "LPTOutTemp",
    "MAP", "EGR_position_desired",
]


def compute_causal_features(df: pd.DataFrame, group_cols=("recording_id", "split")) -> pd.DataFrame:
    """Compute causal rolling stats (w=5, 10) and first diff within each group."""
    df = df.reset_index(drop=True).copy()
    new_cols = {}

    if group_cols is not None and all(c in df.columns for c in group_cols):
        grouped = df.groupby(list(group_cols), sort=False)
        for window in (5, 10):
            for col in SIGNALS:
                rolling = grouped[col].rolling(window=window, min_periods=1)
                new_cols[f"{col}_roll_mean_{window}"] = (
                    rolling.mean().reset_index(level=[0, 1], drop=True).astype(np.float32)
                )
                new_cols[f"{col}_roll_std_{window}"] = (
                    rolling.std(ddof=0).reset_index(level=[0, 1], drop=True).fillna(0.0).astype(np.float32)
                )
        for col in SIGNALS:
            new_cols[f"{col}_diff"] = grouped[col].diff().fillna(0.0).astype(np.float32)
    else:
        # Single sequence / inference batch without recording_id/split metadata
        for window in (5, 10):
            for col in SIGNALS:
                rolling = df[col].rolling(window=window, min_periods=1)
                new_cols[f"{col}_roll_mean_{window}"] = rolling.mean().astype(np.float32)
                new_cols[f"{col}_roll_std_{window}"] = rolling.std(ddof=0).fillna(0.0).astype(np.float32)
        for col in SIGNALS:
            new_cols[f"{col}_diff"] = df[col].diff().fillna(0.0).astype(np.float32)

    feat_df = pd.DataFrame(new_cols, index=df.index)
    return pd.concat([df, feat_df], axis=1)


def validate_no_boundary_crossing(df: pd.DataFrame) -> None:
    """Verify mathematically that segment start rows do not use prior segment values."""
    seg_starts = df.groupby(["recording_id", "split"], sort=False).head(1).index
    if len(seg_starts) != 66:  # 33 recordings * 2 splits
        raise AssertionError(f"Expected 66 (recording_id, split) segments, got {len(seg_starts)}.")

    for col in SIGNALS:
        if not np.allclose(df.loc[seg_starts, f"{col}_roll_mean_5"], df.loc[seg_starts, col], atol=1e-6):
            raise AssertionError(f"Boundary leak in {col}_roll_mean_5!")
        if not np.allclose(df.loc[seg_starts, f"{col}_roll_mean_10"], df.loc[seg_starts, col], atol=1e-6):
            raise AssertionError(f"Boundary leak in {col}_roll_mean_10!")
        if not np.allclose(df.loc[seg_starts, f"{col}_roll_std_5"], 0.0, atol=1e-6):
            raise AssertionError(f"Boundary leak in {col}_roll_std_5!")
        if not np.allclose(df.loc[seg_starts, f"{col}_roll_std_10"], 0.0, atol=1e-6):
            raise AssertionError(f"Boundary leak in {col}_roll_std_10!")
        if not np.allclose(df.loc[seg_starts, f"{col}_diff"], 0.0, atol=1e-6):
            raise AssertionError(f"Boundary leak in {col}_diff!")


def main() -> None:
    print("=" * 70)
    print("AUTOGUARD AI - FEATURE ENGINEERING PIPELINE V2")
    print("=" * 70)

    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Prepared v2 dataset not found: {INPUT_PATH}")

    df = pd.read_parquet(INPUT_PATH)
    print(f"\n[1] Loaded prepared v2 dataset: shape={df.shape}")

    df_feat = compute_causal_features(df, group_cols=("recording_id", "split"))

    engineered_cols = [
        c for c in df_feat.columns
        if any(c.endswith(s) for s in ("_roll_mean_5", "_roll_std_5", "_roll_mean_10", "_roll_std_10", "_diff"))
    ]
    all_feature_cols = SIGNALS + engineered_cols

    if df_feat[all_feature_cols].isna().any().any():
        raise ValueError("Missing values detected in engineered features.")
    if not np.isfinite(df_feat[all_feature_cols].to_numpy()).all():
        raise ValueError("Non-finite values detected in engineered features.")

    print("[2] Validating no recording or train/test boundary crossing...")
    validate_no_boundary_crossing(df_feat)
    print("    Boundary check PASSED across all 66 (recording_id, split) segments.")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_feat.to_parquet(OUTPUT_PATH, index=False)

    print(f"\n[3] Saved v2 feature dataset: {OUTPUT_PATH}")
    print(f"    Base signals: {len(SIGNALS)}")
    print(f"    Engineered features: {len(engineered_cols)}")
    print(f"    Total model features: {len(all_feature_cols)}")
    print(f"    Total columns (with metadata): {df_feat.shape[1]}")
    print(f"    Total rows: {df_feat.shape[0]}")
    print("FEATURE ENGINEERING V2 COMPLETED & VALIDATED.")


if __name__ == "__main__":
    main()

