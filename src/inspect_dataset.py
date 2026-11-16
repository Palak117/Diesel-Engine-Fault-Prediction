
import pandas as pd

df = pd.read_parquet("data/main_df_standardized.parquet")

print("\n========== DATASET INFORMATION ==========")
print("Shape:", df.shape)
print("Duplicate rows:", df.duplicated().sum())

print("\n========== FAULT TYPE DISTRIBUTION ==========")
print(df["fault_type"].value_counts(dropna=False))

print("\n========== FLAG DISTRIBUTION ==========")
print(df["flag"].value_counts(dropna=False))

print("\n========== DRIVE CYCLE DISTRIBUTION ==========")
print(df["drive_cycle"].value_counts(dropna=False))

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== FAULT TYPE BY DRIVE CYCLE ==========")
print(pd.crosstab(df["drive_cycle"], df["fault_type"]))

print("\n========== NUMERICAL SUMMARY ==========")
print(df.describe().T)
