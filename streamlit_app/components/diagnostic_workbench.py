"""Diagnostic Workbench component for Streamlit adaptation."""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from backend.schemas import REQUIRED_SIGNALS
from backend.services.physical_units import (
    PHYSICAL_UNITS_CATALOG,
    DIESEL_PHYSICAL_CALIBRATION,
    convert_and_audit_inputs,
)
from streamlit_app.utils import get_model_service, get_database_manager


def render_diagnostic_workbench():
    st.header("Diagnostic Workbench")
    st.caption("Real-Time Multi-Channel Condition Screening, 10-Class Fault Isolation & Physics Residual Diagnostics")

    ml = get_model_service()
    db = get_database_manager()

    # 1. Engine Selector
    engines = db.list_engines()
    engine_ids = [e["engine_id"] for e in engines] if engines else ["ENG-001"]
    engine_names = {e["engine_id"]: f"{e['engine_id']} — {e['name']}" for e in engines} if engines else {"ENG-001": "ENG-001 — Fleet Engine Alpha"}
    
    col_eng, col_mode = st.columns([1, 1])
    with col_eng:
        selected_engine = st.selectbox(
            "Registered Diesel Engine",
            options=engine_ids,
            format_func=lambda x: engine_names.get(x, x),
            key="diag_engine_select"
        )
    with col_mode:
        input_mode = st.radio(
            "Sensor Input Mode",
            options=["standardized_zscore", "physical_measurement"],
            format_func=lambda x: "Standardized Z-Score Inputs (Model Baseline)" if x == "standardized_zscore" else "Actual Physical Measurements (Engineering Units)",
            horizontal=True,
            key="diag_mode_select"
        )

    # 2. Offline Accuracy Benchmark KPI Summary
    with st.expander("Offline Chronological Test Accuracy & Model Architecture", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Binary Screening Accuracy", "89.24%", help="Evaluated on untouched chronological test split")
        c2.metric("Binary Balanced Accuracy", "92.54%", help="Balanced across healthy and fault classes")
        c3.metric("10-Class Isolation Accuracy", "77.60%", help="10-class fault isolation on untouched test split")
        c4.metric("Fault Detection Recall", "86.33%", help="Sensitivity to active anomalies")
        st.info("These metrics reflect verified offline benchmark test performance on untouched operational drive cycles.")

    # 3. Presets & Controls
    st.subheader("Sensor Telemetry Input")
    st.write("Load a verified benchmark operating point or manually adjust sensor telemetry:")

    col_p1, col_p2, col_p3, col_p4, col_p5 = st.columns(5)
    
    # Preset definitions
    healthy_z = {s: 0.0 for s in REQUIRED_SIGNALS}
    if ml.sample_sequences and "Healthy" in ml.sample_sequences:
        healthy_z = ml.sample_sequences["Healthy"]["steps"][0]

    healthy_phys = {
        "EngRPM": 2000.0, "MAP": 145.0, "MAF": 48.0, "TempEGR": 240.0, "ExTemp": 420.0,
        "InjQty_pilot": 1.2, "InjQty_main": 14.5, "InjQuantity": 15.7, "InjPrs": 95.0,
        "RailPressure": 95.0, "InjCrv_main": 14.5, "EGR_position_desired": 28.0,
        "EGR_feedback": 28.0, "O2_downstream": 0.08, "NOx_downstream": 0.04,
        "PedalPos": 35.0, "Speed": 70.0
    }

    if "current_inputs" not in st.session_state:
        st.session_state.current_inputs = healthy_phys if input_mode == "physical_measurement" else healthy_z

    with col_p1:
        if st.button("Healthy Baseline", use_container_width=True):
            st.session_state.current_inputs = healthy_phys if input_mode == "physical_measurement" else healthy_z
            st.rerun()
    with col_p2:
        if st.button("EGR Valve Clog 20%", use_container_width=True):
            if input_mode == "physical_measurement":
                d = dict(healthy_phys)
                d["EGR_feedback"] = 12.0
                d["TempEGR"] = 285.0
                st.session_state.current_inputs = d
            else:
                d = dict(healthy_z)
                d["EGR_feedback"] = -1.8
                d["TempEGR"] = 1.6
                st.session_state.current_inputs = d
            st.rerun()
    with col_p3:
        if st.button("MAF Sensor Drift -70%", use_container_width=True):
            if input_mode == "physical_measurement":
                d = dict(healthy_phys)
                d["MAF"] = 14.4
                st.session_state.current_inputs = d
            else:
                d = dict(healthy_z)
                d["MAF"] = -2.8
                st.session_state.current_inputs = d
            st.rerun()
    with col_p4:
        if st.button("MAP Sensor Drift -70%", use_container_width=True):
            if input_mode == "physical_measurement":
                d = dict(healthy_phys)
                d["MAP"] = 43.5
                st.session_state.current_inputs = d
            else:
                d = dict(healthy_z)
                d["MAP"] = -2.7
                st.session_state.current_inputs = d
            st.rerun()
    with col_p5:
        if st.button("Clear / Reset", use_container_width=True):
            st.session_state.current_inputs = {s: 0.0 for s in REQUIRED_SIGNALS}
            st.rerun()

    # 4. Form inputs across 3 sensor categories
    input_values = {}
    with st.form("diagnostic_form"):
        tab_air, tab_fuel, tab_speed = st.tabs(["Airflow & EGR Dynamics", "Common Rail & Injection", "Engine Speed & Exhaust"])

        with tab_air:
            c1, c2 = st.columns(2)
            air_signals = ["MAF", "MAP", "TempEGR", "EGR_position_desired", "EGR_feedback", "O2_downstream"]
            for i, sig in enumerate(air_signals):
                col = c1 if i % 2 == 0 else c2
                meta = PHYSICAL_UNITS_CATALOG.get(sig, {})
                unit = meta.get("engineering_unit", "Z") if input_mode == "physical_measurement" else "Z-Score"
                cur_val = float(st.session_state.current_inputs.get(sig, 0.0))
                with col:
                    input_values[sig] = st.number_input(
                        f"{sig} ({unit})",
                        value=cur_val,
                        step=1.0 if input_mode == "physical_measurement" else 0.1,
                        format="%.2f",
                        key=f"input_{sig}"
                    )

        with tab_fuel:
            c1, c2 = st.columns(2)
            fuel_signals = ["RailPressure", "InjPrs", "InjQuantity", "InjQty_main", "InjQty_pilot", "InjCrv_main"]
            for i, sig in enumerate(fuel_signals):
                col = c1 if i % 2 == 0 else c2
                meta = PHYSICAL_UNITS_CATALOG.get(sig, {})
                unit = meta.get("engineering_unit", "Z") if input_mode == "physical_measurement" else "Z-Score"
                cur_val = float(st.session_state.current_inputs.get(sig, 0.0))
                with col:
                    input_values[sig] = st.number_input(
                        f"{sig} ({unit})",
                        value=cur_val,
                        step=1.0 if input_mode == "physical_measurement" else 0.1,
                        format="%.2f",
                        key=f"input_{sig}"
                    )

        with tab_speed:
            c1, c2 = st.columns(2)
            speed_signals = ["EngRPM", "ExTemp", "NOx_downstream", "PedalPos", "Speed"]
            for i, sig in enumerate(speed_signals):
                col = c1 if i % 2 == 0 else c2
                meta = PHYSICAL_UNITS_CATALOG.get(sig, {})
                unit = meta.get("engineering_unit", "Z") if input_mode == "physical_measurement" else "Z-Score"
                cur_val = float(st.session_state.current_inputs.get(sig, 0.0))
                with col:
                    input_values[sig] = st.number_input(
                        f"{sig} ({unit})",
                        value=cur_val,
                        step=10.0 if (sig in ["EngRPM", "ExTemp"] and input_mode == "physical_measurement") else 0.1,
                        format="%.2f",
                        key=f"input_{sig}"
                    )

        submit_btn = st.form_submit_button("Run Engine & Sensor Diagnosis", type="primary", use_container_width=True)

    # 5. Process Diagnosis
    if submit_btn:
        st.session_state.current_inputs = input_values
        with st.spinner("Executing 17-channel neural screening and physics residual calculation..."):
            audit_result = None
            if input_mode == "physical_measurement":
                audit_result = convert_and_audit_inputs(
                    raw_inputs=input_values,
                    input_mode="physical_measurement"
                )
                model_inputs = audit_result["converted_signals"]
            else:
                model_inputs = input_values

            # Retrieve recent readings for context
            recent_readings = db.get_recent_readings(selected_engine, limit=5)
            context_rows = [r["signals"] for r in recent_readings if all(s in r["signals"] for s in REQUIRED_SIGNALS)]
            
            # Run prediction
            pred_res = ml.predict_with_context(
                context_rows=context_rows,
                latest_signals=model_inputs,
            )

            # Persist to database
            reading_id = db.insert_sensor_reading(
                engine_id=selected_engine,
                signals=model_inputs,
                source="streamlit_workbench",
                input_mode=input_mode,
                raw_inputs=input_values,
                converted_signals=model_inputs,
            )
            pred_id, ticket_id = db.insert_prediction_and_maintenance(
                engine_id=selected_engine,
                reading_id=reading_id,
                pred_payload=pred_res,
                maint_payload=None,
            )

        st.success(f"Diagnosis completed successfully! Recorded as Prediction #{pred_id} (Reading #{reading_id}).")

        # 6. Display Diagnostic Results
        st.subheader("Diagnostic Results & Health Assessment")
        
        # Calibration card if physical mode
        if audit_result:
            with st.expander("Physical Measurement Calibration & Conversion Audit", expanded=True):
                st.markdown(
                    f"**Formula:** $z = \\frac{{x - \\mu}}{{\\sigma}}$ &nbsp;|&nbsp; "
                    f"**Calibrated Channels:** {len(audit_result.get('converted_signals', {}))}/17 &nbsp;|&nbsp; "
                    f"**Range Warnings:** {len(audit_result.get('warnings', []))}"
                )
                if audit_result.get("warnings"):
                    for w in audit_result["warnings"]:
                        st.warning(f"⚠️ {w.get('signal')}: {w.get('message')}")
                else:
                    st.success("All 17 physical channels are within calibrated automotive diesel operational bounds.")

        # Top KPI Cards
        k1, k2, k3, k4 = st.columns(4)
        is_healthy = pred_res["condition"] == "Healthy"
        
        with k1:
            st.metric(
                "Binary Condition",
                pred_res["condition"],
                delta="Normal" if is_healthy else "Active Fault Detected",
                delta_color="normal" if is_healthy else "inverse"
            )
        with k2:
            st.metric(
                "Fault Probability",
                f"{pred_res['fault_probability']:.1%}",
                delta=f"Healthy: {pred_res['healthy_probability']:.1%}",
                delta_color="off"
            )
        with k3:
            st.metric(
                "Isolated Fault Category",
                pred_res["predicted_fault_category"],
                delta=f"Confidence: {pred_res['multiclass_confidence']:.1%}",
                delta_color="off"
            )
        with k4:
            res_norm = pred_res["health_residual_norm"]
            st.metric(
                "Physics Residual (||r||₂)",
                f"{res_norm:.2f}",
                delta="Below threshold (<2.78)" if res_norm < 2.78 else "Elevated residual anomaly",
                delta_color="normal" if res_norm < 2.78 else "inverse"
            )

        # 7. Probability Distribution & Physics Residual Chart
        col_chart1, col_chart2 = st.columns([1, 1])
        with col_chart1:
            st.markdown("##### 10-Class Fault Isolation Distribution")
            probs = pred_res.get("multiclass_probabilities", {})
            if probs:
                df_probs = pd.DataFrame(list(probs.items()), columns=["Fault Category", "Probability"]).sort_values("Probability", ascending=True)
                fig_probs = px.bar(
                    df_probs,
                    x="Probability",
                    y="Fault Category",
                    orientation="h",
                    color="Probability",
                    color_continuous_scale="Tealgrn" if is_healthy else "Reds",
                    text=df_probs["Probability"].apply(lambda v: f"{v:.1%}")
                )
                fig_probs.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_probs, use_container_width=True)

        with col_chart2:
            st.markdown("##### Physics Residual Breakdown by Channel")
            res_dict = pred_res.get("physics_residuals", {})
            if res_dict:
                df_res = pd.DataFrame(list(res_dict.items()), columns=["Sensor", "Residual"]).sort_values("Residual", key=abs, ascending=False).head(8)
                fig_res = px.bar(
                    df_res,
                    x="Sensor",
                    y="Residual",
                    color=df_res["Residual"].apply(lambda x: "High Anomaly" if abs(x) > 2.0 else "Normal"),
                    color_discrete_map={"Normal": "#00d4ff", "High Anomaly": "#ff4b4b"}
                )
                fig_res.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_res, use_container_width=True)

        # 8. Sensor Condition Cards
        st.markdown("##### Sensor-Level Condition Assessment")
        sensor_diags = pred_res.get("sensor_diagnostics", {})
        abn = sensor_diags.get("abnormal_sensors", [])
        watch = sensor_diags.get("watch_sensors", [])
        
        c_norm, c_watch, c_abn = st.columns(3)
        c_norm.success(f"Normal Sensors: {len(REQUIRED_SIGNALS) - len(abn) - len(watch)} / 17")
        if watch:
            c_watch.warning(f"Watch Level: {', '.join(watch)}")
        else:
            c_watch.info("Watch Level: 0 Sensors")
        if abn:
            c_abn.error(f"Abnormal Sensors: {', '.join(abn)}")
        else:
            c_abn.success("Abnormal Sensors: 0 Sensors")
