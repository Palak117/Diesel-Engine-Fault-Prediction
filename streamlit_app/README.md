# Streamlit Community Cloud Deployment Guide — AutoGuard AI V2

**Official Project Title:** *Machine Learning-Based Diesel Engine Fault Prediction and Predictive Maintenance*  
**GitHub Repository:** `https://github.com/Palak117/Diesel-Engine-Fault-Prediction`  
**Deployment Platform:** Streamlit Community Cloud ([share.streamlit.io](https://share.streamlit.io/))  

---

## 1. Overview

This adaptation provides a complete, cloud-deployable web application for **AutoGuard AI V2** designed specifically for **Streamlit Community Cloud**. It reuses 100% of the validated production machine learning models, physics residual algorithms, and database structures from the core system without retraining or modifying any model artifacts.

### Key Capabilities Included:
1. **Diagnostic Workbench:** Dual input modes (Standardized Z-Score and Physical Measurements), 17-channel telemetry screening, healthy/fault presets, binary condition classification, 10-class fault isolation distribution, physics residual norm ($\|r\|_2$), and calibration audit cards.
2. **Future Forecasting:** Strict 5-reading chronological validation requirement, recursive multi-horizon trajectories (+1, +3, +5, +10 steps), interactive Plotly curves, reliability metrics ($R^2$ and MAE), and ground-truth verification log.
3. **Digital Twin:** Interactive 3D spatial subsystem topology mapping (11 diesel components), live telemetry stream monitoring, and dynamic engine health index calculation.
4. **History & Maintenance:** Work order management, full ticket lifecycle (`Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved`), and the mandatory **Post-Repair Verification Gate** (direct resolution blocked without verified clean telemetry).
5. **Analytics & Audit:** Curriculum-aligned model candidate comparison (MLP, Logistic Regression, XGBoost), offline test benchmarks (89.24% binary, 77.60% multiclass), fleet scope filters, and cryptographic SHA-256 model integrity audit.

---

## 2. Step-by-Step Streamlit Cloud Deployment Instructions

### Step 1: Sign in to Streamlit Community Cloud
1. Navigate to **[share.streamlit.io](https://share.streamlit.io/)**.
2. Sign in with your **GitHub account** (`Palak117`).

### Step 2: Create a New App
1. Click the **"New app"** button.
2. Configure the repository settings:
   - **Repository:** `Palak117/Diesel-Engine-Fault-Prediction`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app/app.py` *(or `streamlit_app.py`)*
   - **App URL (optional):** Choose your custom subdomain (e.g. `autoguard-ai.streamlit.app`).

### Step 3: Configure Advanced Settings (Python Version)
1. Click on **"Advanced settings"** before deploying.
2. Under **Python version**, select: **`3.10`** *(or `3.11`)*.
   *(This ensures pre-compiled binary wheels for NumPy, Pandas, Scikit-learn, and Plotly are installed without compilation errors).*
3. Under **Secrets**, you may leave it empty for default SQLite operation, or configure an external database URL if desired (see Section 3 below).
4. Click **"Save"**.

### Step 4: Deploy!
1. Click **"Deploy!"**.
2. Streamlit Cloud will automatically clone the repository, install dependencies from `streamlit_app/requirements.txt`, load the frozen production models, and launch the application.
3. Deployment typically takes **under 2 minutes**.

---

## 3. Database Persistence & Cloud Storage Strategy

### Ephemeral Container Behavior on Streamlit Cloud
Streamlit Community Cloud instances run inside isolated Linux containers with ephemeral local storage:
- When the container restarts or wakes from sleep, any changes written purely to a local SQLite database in the container are reset.
- **Out-of-the-Box Cloud Seeding:** When deployed on Streamlit Cloud without the local production database, the application's built-in `seed_cloud_demo_data()` function automatically initializes the complete schema and seeds `ENG-001 Fleet Engine Alpha` with verified baseline readings, so the app is immediately operational.

### Permanent Cloud Persistence (Optional External Database)
For persistent production storage across container restarts, you can link an external cloud database:
1. Create a free hosted PostgreSQL database on **[Supabase](https://supabase.com/)** or **[Neon](https://neon.tech/)**.
2. In your Streamlit Cloud app dashboard, open **Settings $\rightarrow$ Secrets**.
3. Add your connection URL:
   ```toml
   [database]
   url = "postgresql://user:password@ep-host.neon.tech/autoguard_db"
   ```
4. AutoGuard AI will automatically detect the connection string and persist all readings, predictions, and work orders to your cloud database.

---

## 4. Frozen Production Model Cryptographic Signatures

All production and experimental machine learning models are verified and frozen:
- **Binary Classifier MLP V2:** `5babb2c1f9b1ca285a3ca6bf9cdfe2187ea14f3f734620908d09adc407caf15c`
- **Multiclass Classifier MLP V2:** `1606eaf2290918539b3a5b18ce610f8ffaad39c362d5249b27e7818a0742e374`
- **Ridge Sensor Forecaster V2:** `dc87a2004bd15e6ed02e14f3296e0ca8a261200e542a33a51ab3ab3af04cf98e`
- **Fault Label Encoder V2:** `62029ee8501dc8c7f575f0ebff175ddbb3f980438383cdee4a2593109767348d`

---

## 5. Local Testing

To test the Streamlit deployment adaptation locally on your development machine:

```powershell
# From the project root (C:\Users\PALAK\Desktop\AutoGuard_AI):
streamlit run streamlit_app/app.py
```
Or:
```powershell
streamlit run streamlit_app.py
```

The application will launch on `http://localhost:8501`.
