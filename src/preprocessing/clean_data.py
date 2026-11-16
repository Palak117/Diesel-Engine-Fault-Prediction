import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================
# AUTOGUARD AI - DATA PREPROCESSING
# ==========================================

DATA_PATH = Path("data/main_df_standardized.parquet")
OUTPUT_PATH = Path("data/processed/engine_data_prepared.parquet")
MANIFEST_PATH = Path("artifacts/recording_split_manifest.csv")
REPORT_PATH = Path("artifacts/preprocessing_report.txt")

SIGNAL_COLUMNS = [
    "TempEGR", "HPCInPrs", "EngRPM", "ExPrs",
    "CACOutTemp", "MAF", "EngTq", "O2concEx",
    "TempCoEGR", "ExTemp", "InThrPos", "NOxconcEx",
    "PrsEGR", "HPCOutTemp", "InTemp", "LPTOutTemp",
    "MAP", "EGR_position_desired"
]

REQUIRED_COLUMNS = SIGNAL_COLUMNS + [
    "drive_cycle", "fault_type", "flag"
]

def main():

    print("=" * 65)
    print("AUTOGUARD AI - PREPROCESSING PIPELINE")
    print("=" * 65)

    # 1. Load original dataset
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_parquet(DATA_PATH)

    print("\n[1] ORIGINAL DATASET")
    print("Shape:", df.shape)

    # 2. Validate schema
    missing_columns = [
        col for col in REQUIRED_COLUMNS if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    print("\n[2] SCHEMA VALIDATION: PASSED")
    print("Engine signals:", len(SIGNAL_COLUMNS))

    # 3. Validate data types
    non_numeric = [
        col for col in SIGNAL_COLUMNS
        if not pd.api.types.is_numeric_dtype(df[col])
    ]

    if non_numeric:
        raise TypeError(f"Non-numeric signals: {non_numeric}")

    if df["fault_type"].isna().any():
        raise ValueError("Missing fault labels detected.")

    if df["drive_cycle"].isna().any():
        raise ValueError("Missing drive-cycle labels detected.")

    # 4. Missing-value analysis
    missing_signals = df[SIGNAL_COLUMNS].isna().sum()

    print("\n[3] MISSING ENGINE SIGNAL VALUES")
    print(missing_signals.to_string())

    # Do not silently remove rows or impute values.
    # Stop if missing signal values require investigation.
    if missing_signals.sum() > 0:
        raise ValueError(
            "Missing engine signal values found. "
            "Review them before proceeding."
        )

    # 5. Duplicate analysis
    duplicate_count = int(df.duplicated().sum())

    print("\n[4] DUPLICATE ANALYSIS")
    print("Exact duplicate rows:", duplicate_count)
    print("Rows will be preserved pending investigation.")

    # 6. Reconstruct recording boundaries
    starts = df.index[df["flag"].notna()].tolist()

    if not starts or starts[0] != 0:
        starts.insert(0, 0)

    ends = starts[1:] + [len(df)]

    if len(starts) != 33:
        raise ValueError(
            f"Expected 33 recording markers, found {len(starts)}."
        )

    # 7. Assign recording IDs and chronological split
    df["recording_id"] = -1
    df["split"] = ""

    manifest = []

    for rid, (start, end) in enumerate(
        zip(starts, ends), start=1
    ):

        segment = df.iloc[start:end]

        if segment["drive_cycle"].nunique() != 1:
            raise ValueError(
                f"Multiple drive cycles in recording {rid}."
            )

        if segment["fault_type"].nunique() != 1:
            raise ValueError(
                f"Multiple fault labels in recording {rid}."
            )

        split_position = start + int(len(segment) * 0.80)

        df.loc[start:end-1, "recording_id"] = rid
        df.loc[start:split_position-1, "split"] = "train"
        df.loc[split_position:end-1, "split"] = "test"

        manifest.append({
            "recording_id": rid,
            "start_row": start,
            "train_end_row": split_position - 1,
            "test_start_row": split_position,
            "end_row": end - 1,
            "total_rows": len(segment),
            "train_rows": split_position - start,
            "test_rows": end - split_position,
            "drive_cycle": segment["drive_cycle"].iloc[0],
            "fault_type": segment["fault_type"].iloc[0]
        })

    manifest_df = pd.DataFrame(manifest)

    # 8. Verify split integrity
    if (df["recording_id"] < 1).any():
        raise ValueError("Unassigned recording IDs.")

    if not df["split"].isin(["train", "test"]).all():
        raise ValueError("Invalid split assignments.")

    train_count = int((df["split"] == "train").sum())
    test_count = int((df["split"] == "test").sum())

    if train_count + test_count != len(df):
        raise ValueError("Split row counts do not match dataset.")

    # 9. Save separate outputs
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    df.to_parquet(OUTPUT_PATH, index=False)
    manifest_df.to_csv(MANIFEST_PATH, index=False)

    # 10. Generate report
    report = []

    report.append("AUTOGUARD AI - PREPROCESSING REPORT")
    report.append("=" * 50)
    report.append(f"Original rows: {len(df)}")
    report.append(f"Engine signals: {len(SIGNAL_COLUMNS)}")
    report.append(f"Recording count: {len(manifest_df)}")
    report.append(f"Exact duplicates: {duplicate_count}")
    report.append(f"Training rows: {train_count}")
    report.append(f"Testing rows: {test_count}")
    report.append(f"Missing signal values: {int(missing_signals.sum())}")
    report.append("\nTraining class distribution:")
    report.append(
        df[df["split"] == "train"]["fault_type"]
        .value_counts().to_string()
    )
    report.append("\nTesting class distribution:")
    report.append(
        df[df["split"] == "test"]["fault_type"]
        .value_counts().to_string()
    )

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print("\n[5] SPLIT SUMMARY")
    print("Training rows:", train_count)
    print("Testing rows:", test_count)

    print("\n[6] CLASS DISTRIBUTION - TRAIN")
    print(df[df["split"] == "train"]["fault_type"].value_counts())

    print("\n[7] CLASS DISTRIBUTION - TEST")
    print(df[df["split"] == "test"]["fault_type"].value_counts())

    print("\n[8] OUTPUT FILES")
    print("Prepared data:", OUTPUT_PATH)
    print("Split manifest:", MANIFEST_PATH)
    print("Report:", REPORT_PATH)

    print("\nPREPROCESSING COMPLETED SUCCESSFULLY.")
    print("Original dataset was not modified.")

if __name__ == "__main__":
    main()
