import pandas as pd
import numpy as np
from pathlib import Path

INPUT = Path("data/processed/engine_data_prepared.parquet")
OUTPUT = Path("data/processed/engine_features.parquet")

SIGNALS = [
    "TempEGR", "HPCInPrs", "EngRPM", "ExPrs",
    "CACOutTemp", "MAF", "EngTq", "O2concEx",
    "TempCoEGR", "ExTemp", "InThrPos", "NOxconcEx",
    "PrsEGR", "HPCOutTemp", "InTemp", "LPTOutTemp",
    "MAP", "EGR_position_desired"
]

def main():
    print("AUTOGUARD AI - FEATURE ENGINEERING")

    df = pd.read_parquet(INPUT)

    # Preserve original row order and metadata.
    df = df.reset_index(drop=True)

    # Process each recording independently.
    grouped = df.groupby("recording_id", sort=False)

    print("\nGenerating causal rolling features...")

    for window in [5, 10]:
        for col in SIGNALS:
            rolling = grouped[col].rolling(
                window=window,
                min_periods=1
            )

            df[f"{col}_roll_mean_{window}"] = (
                rolling.mean().reset_index(level=0, drop=True)
            )

            df[f"{col}_roll_std_{window}"] = (
                rolling.std().reset_index(level=0, drop=True)
                .fillna(0)
            )

    # First difference, calculated separately per recording.
    for col in SIGNALS:
        df[f"{col}_diff"] = (
            grouped[col].diff().fillna(0)
        )

    # Check feature integrity.
    feature_columns = [
        c for c in df.columns
        if any(c.endswith(suffix) for suffix in
               ["_roll_mean_5", "_roll_std_5",
                "_roll_mean_10", "_roll_std_10", "_diff"])
    ]

    if df[feature_columns].isna().any().any():
        raise ValueError("Missing engineered feature values.")

    if not np.isfinite(df[feature_columns].to_numpy()).all():
        raise ValueError("Non-finite engineered feature values.")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUTPUT, index=False)

    print("\nFEATURE ENGINEERING COMPLETED")
    print("Original features:", len(SIGNALS))
    print("New engineered features:", len(feature_columns))
    print("Total columns:", len(df.columns))
    print("Rows:", len(df))
    print("Output:", OUTPUT)
    print("Original dataset remains unchanged.")

if __name__ == "__main__":
    main()
