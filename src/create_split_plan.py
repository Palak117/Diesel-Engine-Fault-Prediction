import pandas as pd
from pathlib import Path

DATA_PATH = Path("data/main_df_standardized.parquet")
OUTPUT_DIR = Path("artifacts")
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_parquet(DATA_PATH)

# Identify recording boundaries
starts = df.index[df["flag"].notna()].tolist()

if not starts or starts[0] != 0:
    starts.insert(0, 0)

ends = starts[1:] + [len(df)]

# Assign recording IDs
df["recording_id"] = 0
manifest = []

for rid, (start, end) in enumerate(zip(starts, ends), start=1):
    df.loc[start:end-1, "recording_id"] = rid

    split_position = start + int((end - start) * 0.80)

    manifest.append({
        "recording_id": rid,
        "start_row": start,
        "train_end_row": split_position - 1,
        "test_start_row": split_position,
        "end_row": end - 1,
        "total_rows": end - start,
        "train_rows": split_position - start,
        "test_rows": end - split_position,
        "drive_cycle": df.loc[start, "drive_cycle"],
        "fault_type": df.loc[start, "fault_type"]
    })

manifest_df = pd.DataFrame(manifest)

# Save the split plan, not modified datasets
manifest_path = OUTPUT_DIR / "recording_split_manifest.csv"
manifest_df.to_csv(manifest_path, index=False)

print("\n========== AUTOGUARD AI SPLIT PLAN ==========")
print(manifest_df.to_string(index=False))

print("\n========== CLASS DISTRIBUTION ==========")
print("\nTraining:")
print(df.groupby("recording_id").apply(
    lambda x: x.iloc[:int(len(x)*0.80)]["fault_type"].value_counts()
).groupby(level=1).sum())

print("\nTesting:")
print(df.groupby("recording_id").apply(
    lambda x: x.iloc[int(len(x)*0.80):]["fault_type"].value_counts()
).groupby(level=1).sum())

print("\nManifest saved:", manifest_path)
print("Original dataset unchanged.")
