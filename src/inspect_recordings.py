import pandas as pd
from pathlib import Path

DATA_PATH = Path("data/main_df_standardized.parquet")

df = pd.read_parquet(DATA_PATH)

print("=" * 65)
print("AUTOGUARD AI - RECORDING STRUCTURE INSPECTION")
print("=" * 65)

# Identify potential recording starts
starts = df.index[df["flag"].notna()].tolist()

# Ensure first row is included
if not starts or starts[0] != 0:
    starts.insert(0, 0)

ends = starts[1:] + [len(df)]

records = []

for recording_id, (start, end) in enumerate(zip(starts, ends), start=1):
    segment = df.iloc[start:end]

    records.append({
        "recording_id": recording_id,
        "start_row": start,
        "end_row": end - 1,
        "rows": len(segment),
        "drive_cycle": segment["drive_cycle"].mode().iloc[0],
        "drive_cycle_count": segment["drive_cycle"].nunique(),
        "fault_types": ", ".join(
            sorted(segment["fault_type"].unique())
        ),
        "fault_type_count": segment["fault_type"].nunique()
    })

summary = pd.DataFrame(records)

print("\nTOTAL RECORDINGS:", len(summary))
print("\nRECORDING SUMMARY:")
print(summary.to_string(index=False))

print("\nDRIVE CYCLE DISTRIBUTION:")
print(df["drive_cycle"].value_counts().to_string())

print("\nFAULT DISTRIBUTION:")
print(df["fault_type"].value_counts().to_string())

print("\nRECORDING MARKER CHECK:")
print("Non-null flags:", df["flag"].notna().sum())
print("First marker positions:", starts[:10])

print("\nSIGNAL COLUMNS:")
signal_columns = df.select_dtypes(include="number").columns.difference(
    ["flag"]
)
print(signal_columns.tolist())

print("\nINSPECTION COMPLETE")
