### Sample 1: Healthy Sample 1 (Steady Operating Point)
- **Source Dataset Row Index:** `main_df_standardized.parquet` row #3500
- **Dataset Split:** `split == 'test'` (Recording #1, `Cycle_EUDC`)
- **Ground-Truth Label:** **Healthy** (`Healthy`)
- **Deployed Model Prediction:** `Healthy` (Category: `Healthy`, Fault Prob: `0.0000`, Priority: `Low`)

| Feature | Value (Standardized z-score) |
| :--- | :---: |
| `EngRPM` | **1.546771** |
| `EngTq` | **-0.866040** |
| `TempEGR` | **0.123744** |
| `TempCoEGR` | **1.195800** |
| `PrsEGR` | **-0.513986** |
| `EGR_position_desired` | **35.507160** |
| `MAF` | **-1.126005** |
| `MAP` | **-0.640422** |
| `HPCInPrs` | **-0.387859** |
| `HPCOutTemp` | **0.874329** |
| `CACOutTemp` | **0.782891** |
| `InTemp` | **1.801885** |
| `InThrPos` | **0.965097** |
| `ExTemp` | **-0.362193** |
| `LPTOutTemp` | **1.114783** |
| `O2concEx` | **0.735191** |
| `NOxconcEx` | **-0.572789** |

```json
{
  "EngRPM": 1.546771,
  "EngTq": -0.86604,
  "TempEGR": 0.123744,
  "TempCoEGR": 1.1958,
  "PrsEGR": -0.513986,
  "EGR_position_desired": 35.50716,
  "MAF": -1.126005,
  "MAP": -0.640422,
  "HPCInPrs": -0.387859,
  "HPCOutTemp": 0.874329,
  "CACOutTemp": 0.782891,
  "InTemp": 1.801885,
  "InThrPos": 0.965097,
  "ExTemp": -0.362193,
  "LPTOutTemp": 1.114783,
  "O2concEx": 0.735191,
  "NOxconcEx": -0.572789
}
```

---

### Sample 2: Healthy Sample 2 (Dynamic RDE Cycle)
- **Source Dataset Row Index:** `main_df_standardized.parquet` row #335000
- **Dataset Split:** `split == 'test'` (Recording #7, `Cycle_RDE_Eifel2`)
- **Ground-Truth Label:** **Healthy** (`Healthy`)
- **Deployed Model Prediction:** `Healthy` (Category: `Healthy`, Fault Prob: `0.0000`, Priority: `Low`)

| Feature | Value (Standardized z-score) |
| :--- | :---: |
| `EngRPM` | **2.009534** |
| `EngTq` | **2.730271** |
| `TempEGR` | **1.395743** |
| `TempCoEGR` | **0.441126** |
| `PrsEGR` | **3.372063** |
| `EGR_position_desired` | **5.170497** |
| `MAF` | **3.519803** |
| `MAP` | **2.368134** |
| `HPCInPrs` | **2.238811** |
| `HPCOutTemp` | **1.669107** |
| `CACOutTemp` | **1.382572** |
| `InTemp` | **0.013134** |
| `InThrPos` | **-1.824658** |
| `ExTemp` | **2.371029** |
| `LPTOutTemp` | **1.133992** |
| `O2concEx` | **-0.955198** |
| `NOxconcEx` | **3.777462** |

```json
{
  "EngRPM": 2.009534,
  "EngTq": 2.730271,
  "TempEGR": 1.395743,
  "TempCoEGR": 0.441126,
  "PrsEGR": 3.372063,
  "EGR_position_desired": 5.170497,
  "MAF": 3.519803,
  "MAP": 2.368134,
  "HPCInPrs": 2.238811,
  "HPCOutTemp": 1.669107,
  "CACOutTemp": 1.382572,
  "InTemp": 0.013134,
  "InThrPos": -1.824658,
  "ExTemp": 2.371029,
  "LPTOutTemp": 1.133992,
  "O2concEx": -0.955198,
  "NOxconcEx": 3.777462
}
```

---

### Sample 3: Faulty Sample 1 (EGR Valve Clog 20%)
- **Source Dataset Row Index:** `main_df_standardized.parquet` row #402000
- **Dataset Split:** `split == 'test'` (Recording #8, `Cycle_RDE_Eifel2`)
- **Ground-Truth Label:** **Faulty** (`EGVClog_20`)
- **Deployed Model Prediction:** `Faulty` (Category: `EGVClog_20`, Fault Prob: `1.0000`, Priority: `High`)

| Feature | Value (Standardized z-score) |
| :--- | :---: |
| `EngRPM` | **0.690610** |
| `EngTq` | **0.501432** |
| `TempEGR` | **0.446566** |
| `TempCoEGR` | **-0.136336** |
| `PrsEGR` | **0.141992** |
| `EGR_position_desired` | **74.999990** |
| `MAF` | **0.470612** |
| `MAP` | **0.257755** |
| `HPCInPrs` | **0.178845** |
| `HPCOutTemp` | **0.313200** |
| `CACOutTemp` | **0.389658** |
| `InTemp` | **-0.239532** |
| `InThrPos` | **-1.361128** |
| `ExTemp` | **0.547708** |
| `LPTOutTemp` | **0.688873** |
| `O2concEx` | **-0.345853** |
| `NOxconcEx` | **0.592729** |

```json
{
  "EngRPM": 0.69061,
  "EngTq": 0.501432,
  "TempEGR": 0.446566,
  "TempCoEGR": -0.136336,
  "PrsEGR": 0.141992,
  "EGR_position_desired": 74.99999,
  "MAF": 0.470612,
  "MAP": 0.257755,
  "HPCInPrs": 0.178845,
  "HPCOutTemp": 0.3132,
  "CACOutTemp": 0.389658,
  "InTemp": -0.239532,
  "InThrPos": -1.361128,
  "ExTemp": 0.547708,
  "LPTOutTemp": 0.688873,
  "O2concEx": -0.345853,
  "NOxconcEx": 0.592729
}
```

---

### Sample 4: Faulty Sample 2 (MAF Low Drift 80%)
- **Source Dataset Row Index:** `main_df_standardized.parquet` row #74000
- **Dataset Split:** `split == 'test'` (Recording #3, `Cycle_RDE_Eifel2`)
- **Ground-Truth Label:** **Faulty** (`MAFLowDrift_80`)
- **Deployed Model Prediction:** `Faulty` (Category: `MAFLowDrift_80`, Fault Prob: `1.0000`, Priority: `High`)

| Feature | Value (Standardized z-score) |
| :--- | :---: |
| `EngRPM` | **0.747153** |
| `EngTq` | **-0.150168** |
| `TempEGR` | **0.002979** |
| `TempCoEGR` | **0.031926** |
| `PrsEGR` | **0.100864** |
| `EGR_position_desired` | **27.311020** |
| `MAF` | **-0.909140** |
| `MAP` | **-0.083754** |
| `HPCInPrs` | **-0.104095** |
| `HPCOutTemp` | **-0.189987** |
| `CACOutTemp` | **0.148803** |
| `InTemp` | **0.240302** |
| `InThrPos` | **0.497465** |
| `ExTemp` | **-0.095686** |
| `LPTOutTemp` | **0.046293** |
| `O2concEx` | **-0.220956** |
| `NOxconcEx` | **-0.392289** |

```json
{
  "EngRPM": 0.747153,
  "EngTq": -0.150168,
  "TempEGR": 0.002979,
  "TempCoEGR": 0.031926,
  "PrsEGR": 0.100864,
  "EGR_position_desired": 27.31102,
  "MAF": -0.90914,
  "MAP": -0.083754,
  "HPCInPrs": -0.104095,
  "HPCOutTemp": -0.189987,
  "CACOutTemp": 0.148803,
  "InTemp": 0.240302,
  "InThrPos": 0.497465,
  "ExTemp": -0.095686,
  "LPTOutTemp": 0.046293,
  "O2concEx": -0.220956,
  "NOxconcEx": -0.392289
}
```

---

### Sample 5: Faulty Sample 3 (MAP Low Drift 70%)
- **Source Dataset Row Index:** `main_df_standardized.parquet` row #206000
- **Dataset Split:** `split == 'test'` (Recording #5, `Cycle_RDE_Eifel2`)
- **Ground-Truth Label:** **Faulty** (`MAPLowDrift_70`)
- **Deployed Model Prediction:** `Faulty` (Category: `MAPLowDrift_70`, Fault Prob: `1.0000`, Priority: `Critical`)

| Feature | Value (Standardized z-score) |
| :--- | :---: |
| `EngRPM` | **0.614563** |
| `EngTq` | **0.207822** |
| `TempEGR` | **0.801160** |
| `TempCoEGR` | **1.015724** |
| `PrsEGR` | **1.458490** |
| `EGR_position_desired` | **22.908120** |
| `MAF` | **-0.280410** |
| `MAP` | **-0.374711** |
| `HPCInPrs` | **0.441529** |
| `HPCOutTemp` | **0.710588** |
| `CACOutTemp` | **0.630513** |
| `InTemp` | **1.449543** |
| `InThrPos` | **-1.678229** |
| `ExTemp` | **0.620026** |
| `LPTOutTemp` | **0.543778** |
| `O2concEx` | **-0.776615** |
| `NOxconcEx` | **-0.357468** |

```json
{
  "EngRPM": 0.614563,
  "EngTq": 0.207822,
  "TempEGR": 0.80116,
  "TempCoEGR": 1.015724,
  "PrsEGR": 1.45849,
  "EGR_position_desired": 22.90812,
  "MAF": -0.28041,
  "MAP": -0.374711,
  "HPCInPrs": 0.441529,
  "HPCOutTemp": 0.710588,
  "CACOutTemp": 0.630513,
  "InTemp": 1.449543,
  "InThrPos": -1.678229,
  "ExTemp": 0.620026,
  "LPTOutTemp": 0.543778,
  "O2concEx": -0.776615,
  "NOxconcEx": -0.357468
}
```

---
