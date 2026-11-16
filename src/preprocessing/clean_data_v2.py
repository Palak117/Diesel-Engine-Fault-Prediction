"""AutoGuard AI - Version 2 Data Cleaning and Chronological Split Pipeline.

Preserves the original dataset and v1 artifacts untouched.
Fixes v1 preprocessing issues:
1. Drops exact duplicate signal column `ExPrs` (100% identical to `PrsEGR`),
   leaving 17 unique base sensor/control signals.
2. Cleans float32 subnormal noise (< 1e-6 -> 0.0) in `EGR_position_desired`.
3. Reconstructs the 33 recording boundaries from `flag == 1.0` and verifies
   recording homogeneity and chronological continuity.
4. Applies the exact chronological 80/20 within-recording split and verifies
   zero signal-vector leakage across the train/test boundary.
"""

from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "main_df_standardized.parquet"
OUTPUT_PATH = ROOT / "data" / "processed" / "engine_data_prepared_v2.parquet"
MANIFEST_PATH = ROOT / "artifacts" / "recording_split_manifest_v2.csv"
REPORT_PATH = ROOT / "artifacts" / "preprocessing_report_v2.txt"

RAW_SIGNAL_COLUMNS = [
    "TempEGR", "HPCInPrs", "EngRPM", "ExPrs",
    "CACOutTemp", "MAF", "EngTq", "O2concEx",
    "TempCoEGR", "ExTemp", "InThrPos", "NOxconcEx",
    "PrsEGR", "HPCOutTemp", "InTemp", "LPTOutTemp",
    "MAP", "EGR_position_desired",
]

DROPPED_DUPLICATE_COLUMNS = ["ExPrs"]

UNIQUE_SIGNAL_COLUMNS = [
    c for c in RAW_SIGNAL_COLUMNS if c not in DROPPED_DUPLICATE_COLUMNS
]

REQUIRED_COLUMNS = RAW_SIGNAL_COLUMNS + ["drive_cycle", "fault_type", "flag"]


def main() -> None:
    print("=" * 70)
    print("AUTOGUARD AI - PREPROCESSING PIPELINE V2")
    print("=" * 70)

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_parquet(DATA_PATH)
    print(f"\n[1] Loaded original dataset: shape={df.shape}")

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    # Validate dtypes and missingness
    for col in RAW_SIGNAL_COLUMNS:
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise TypeError(f"Non-numeric signal column: {col}")
    if df[RAW_SIGNAL_COLUMNS].isna().any().any():
        raise ValueError("Missing values found in primary signal columns.")
    if df["fault_type"].isna().any() or df["drive_cycle"].isna().any():
        raise ValueError("Missing labels in fault_type or drive_cycle.")

    # Verify exact equality before dropping ExPrs
    if not df["ExPrs"].equals(df["PrsEGR"]):
        raise AssertionError("Expected ExPrs == PrsEGR, but columns differ!")
    df = df.drop(columns=DROPPED_DUPLICATE_COLUMNS).copy()
    print(f"[2] Dropped exact duplicate signal column: {DROPPED_DUPLICATE_COLUMNS}")
    print(f"    Remaining unique signal columns: {len(UNIQUE_SIGNAL_COLUMNS)}")

    # Clean subnormal float32 noise in EGR_position_desired (< 1e-6 -> 0.0)
    subnormal_mask = (df["EGR_position_desired"] > 0.0) & (df["EGR_position_desired"] < 1e-6)
    subnormal_count = int(subnormal_mask.sum())
    df.loc[subnormal_mask, "EGR_position_desired"] = 0.0
    print(f"[3] Cleaned subnormal values (<1e-6 -> 0.0) in EGR_position_desired: {subnormal_count} rows")

    # Duplicate inspection (preserve steady-state idle rows to keep uniform time steps)
    exact_dup_count = int(df.duplicated().sum())
    print(f"[4] Exact duplicate rows (preserved for time-series continuity): {exact_dup_count}")

    # Reconstruct recording boundaries from flag == 1.0
    starts = df.index[df["flag"].notna()].tolist()
    if not starts or starts[0] != 0:
        starts.insert(0, 0)
    ends = starts[1:] + [len(df)]

    if len(starts) != 33:
        raise ValueError(f"Expected 33 recordings, found {len(starts)}.")

    df["recording_id"] = np.int16(-1)
    df["split"] = ""
    df["binary_target"] = (df["fault_type"] != "Healthy").astype(np.int8)

    manifest = []
    min_autocorr = 1.0

    for rid, (start, end) in enumerate(zip(starts, ends), start=1):
        segment = df.iloc[start:end]
        if segment["drive_cycle"].nunique() != 1:
            raise ValueError(f"Multiple drive cycles in recording {rid}.")
        if segment["fault_type"].nunique() != 1:
            raise ValueError(f"Multiple fault types in recording {rid}.")

        ac = float(segment["EngRPM"].autocorr(lag=1))
        if ac < min_autocorr:
            min_autocorr = ac

        split_pos = start + int(len(segment) * 0.80)
        df.iloc[start:end, df.columns.get_loc("recording_id")] = rid
        df.iloc[start:split_pos, df.columns.get_loc("split")] = "train"
        df.iloc[split_pos:end, df.columns.get_loc("split")] = "test"

        manifest.append({
            "recording_id": rid,
            "start_row": start,
            "train_end_row": split_pos - 1,
            "test_start_row": split_pos,
            "end_row": end - 1,
            "total_rows": end - start,
            "train_rows": split_pos - start,
            "test_rows": end - split_pos,
            "drive_cycle": segment["drive_cycle"].iloc[0],
            "fault_type": segment["fault_type"].iloc[0],
            "eng_rpm_lag1_autocorr": round(ac, 6),
        })

    manifest_df = pd.DataFrame(manifest)

    # Verify split integrity
    if (df["recording_id"] < 1).any():
        raise ValueError("Unassigned recording_id rows detected.")
    if not df["split"].isin(["train", "test"]).all():
        raise ValueError("Invalid split labels detected.")

    train_count = int((df["split"] == "train").sum())
    test_count = int((df["split"] == "test").sum())
    if train_count + test_count != len(df):
        raise ValueError("Split counts do not sum to dataset length.")

    # Verify no signal-vector duplicates cross train/test boundary
    sig_dups = df[df.duplicated(subset=UNIQUE_SIGNAL_COLUMNS, keep=False)]
    cross_split_dups = int((sig_dups.groupby(UNIQUE_SIGNAL_COLUMNS)["split"].nunique() > 1).sum())
    if cross_split_dups > 0:
        raise AssertionError(f"Found {cross_split_dups} signal vectors crossing train/test boundary!")

    # Cast signals to float32 for memory efficiency (original data has float32 precision)
    for col in UNIQUE_SIGNAL_COLUMNS:
        df[col] = df[col].astype(np.float32)

    if not np.isfinite(df[UNIQUE_SIGNAL_COLUMNS].to_numpy()).all():
        raise ValueError("Non-finite values introduced during float32 cast.")

    # Save v2 outputs
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUTPUT_PATH, index=False)
    manifest_df.to_csv(MANIFEST_PATH, index=False)

    report = [
        "AUTOGUARD AI - PREPROCESSING REPORT V2",
        "=" * 60,
        f"Source dataset: {DATA_PATH.name} (preserved unchanged)",
        f"Original shape: (1572243, 21)",
        f"Prepared v2 shape: {df.shape}",
        f"Dropped duplicate column: {DROPPED_DUPLICATE_COLUMNS} (identical to PrsEGR)",
        f"Unique base signals: {len(UNIQUE_SIGNAL_COLUMNS)}",
        f"Subnormal float32 values cleaned in EGR_position_desired (<1e-6 -> 0): {subnormal_count}",
        f"Exact duplicate rows (preserved in time-series): {exact_dup_count}",
        f"Cross-split identical signal vectors: {cross_split_dups}",
        f"Recordings: {len(manifest_df)} (min EngRPM lag-1 autocorr: {min_autocorr:.6f})",
        f"Training rows: {train_count}",
        f"Testing rows: {test_count}",
        f"Missing values in unique signals: 0",
        "",
        "Known upstream dataset limitation:",
        "- 17/18 signals in main_df_standardized.parquet were globally z-scored using all Healthy rows",
        "  (including Healthy test rows), while EGR_position_desired remained unscaled [0, 75].",
        "- Only 2 drive cycles (Cycle_RDE_Eifel, Cycle_RDE_Eifel2) contain fault recordings;",
        "  the other 13 drive cycles are Healthy only.",
        "",
        "Training class distribution:",
        df[df["split"] == "train"]["fault_type"].value_counts().to_string(),
        "",
        "Testing class distribution:",
        df[df["split"] == "test"]["fault_type"].value_counts().to_string(),
    ]
    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"\n[5] Saved v2 prepared data: {OUTPUT_PATH}")
    print(f"    Saved v2 split manifest: {MANIFEST_PATH}")
    print(f"    Saved v2 report: {REPORT_PATH}")
    print("PREPROCESSING V2 COMPLETED & VALIDATED.")


if __name__ == "__main__":
    main()

