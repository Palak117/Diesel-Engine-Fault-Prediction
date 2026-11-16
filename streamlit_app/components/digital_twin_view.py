"""Digital Twin component for Streamlit adaptation."""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from backend.schemas import REQUIRED_SIGNALS
from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION
from streamlit_app.utils import get_model_service, get_database_manager


# 11 Automotive Diesel Engine Subsystems
DIESEL_SUBSYSTEMS = [
    {"name": "Common Rail System", "sensor": "RailPressure", "desc": "High-pressure fuel accumulator distributing diesel to injectors", "typical": "95.0 MPa"},
    {"name": "Turbocharger", "sensor": "MAP", "desc": "Exhaust-driven turbine boosting intake air charge pressure", "typical": "145.0 kPa"},
    {"name": "Intake Manifold", "sensor": "MAP", "desc": "Intake plenum delivering pressurized air to cylinders", "typical": "145.0 kPa"},
    {"name": "Exhaust Manifold", "sensor": "ExTemp", "desc": "Exhaust gas runner collecting post-combustion discharge", "typical": "420.0 °C"},
    {"name": "EGR Valve Assembly", "sensor": "TempEGR", "desc": "Exhaust gas recirculation loop reducing peak NOx combustion temps", "typical": "240.0 °C"},
    {"name": "Cylinder Head & Valvetrain", "sensor": "EngRPM", "desc": "Overhead camshaft, intake/exhaust valves, and glow plugs", "typical": "2000.0 RPM"},
    {"name": "Engine Block & Crankcase", "sensor": "EngRPM", "desc": "Cast-iron block housing reciprocating pistons and crankshaft", "typical": "2000.0 RPM"},
    {"name": "Oil Sump & Lubrication", "sensor": "Speed", "desc": "Pressurized lubrication circuit for main bearings and journals", "typical": "Normal Level"},
    {"name": "Air Filter & MAF Sensor", "sensor": "MAF", "desc": "Induction filtration and hot-wire mass airflow meter", "typical": "48.0 g/s"},
    {"name": "Charge Air Intercooler", "sensor": "MAF", "desc": "Air-to-air heat exchanger cooling compressed turbo discharge", "typical": "Normal Flow"},
    {"name": "High-Pressure Fuel Pump", "sensor": "InjPrs", "desc": "Cam-driven plunger pump generating up to 200 MPa rail pressure", "typical": "95.0 MPa"},
]


def render_digital_twin_view():
    st.header("Diesel Engine Digital Twin")
    st.caption("Spatial Subsystem Telemetry Mapping, Health Index Computation & Stream Monitoring")

    st.info(
        "ℹ️ **Streamlit Adaptation Notice:** This interactive dashboard represents a Streamlit Plotly adaptation of the "
        "spatial engine telemetry. The full desktop client features the hardware-accelerated 3D WebGL Three.js spatial view."
    )

    ml = get_model_service()
    db = get_database_manager()

    engines = db.list_engines()
    engine_ids = [e["engine_id"] for e in engines] if engines else ["ENG-001"]
    
    col_eng, col_view = st.columns([1, 1])
    with col_eng:
        selected_engine = st.selectbox("Active Digital Twin Engine", options=engine_ids, key="twin_eng")
    with col_view:
        view_mode = st.radio("Telemetry Mode", options=["Engineering Physical Units", "Standardized Z-Score"], horizontal=True)

    # 1. Fetch latest reading & compute health index
    recent = db.get_recent_readings(selected_engine, limit=1)
    latest_reading = recent[0] if recent else None
    
    signals = latest_reading.get("signals", {}) if latest_reading else {s: 0.0 for s in REQUIRED_SIGNALS}
    
    # Calculate health index (100 - fault penalty)
    # If recent prediction exists, extract fault prob
    predictions = db.get_predictions_for_engine(selected_engine, limit=1) if hasattr(db, "get_predictions_for_engine") else []
    
    # Run immediate health check
    res = ml.predict_with_context(context_rows=[], latest_signals=signals)
    fault_prob = res.get("fault_probability", 0.0)
    res_norm = res.get("health_residual_norm", 1.80)
    health_index = max(10.0, min(100.0, 100.0 - (fault_prob * 70.0) - (max(0.0, res_norm - 2.78) * 10.0)))

    # 2. Top Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Engine Health Index", f"{health_index:.1f} / 100", delta="Healthy Condition" if health_index > 75 else "Attention Required", delta_color="normal" if health_index > 75 else "inverse")
    c2.metric("Telemetry Stream State", "Active / Ingesting", delta=f"Last Sync: {latest_reading.get('recorded_at', 'Live')[:19] if latest_reading else 'Live'}")
    c3.metric("Operating Condition", res.get("condition", "Healthy"), delta=f"Fault Prob: {fault_prob:.1%}", delta_color="normal" if res.get("condition") == "Healthy" else "inverse")
    c4.metric("Physics Residual", f"{res_norm:.2f}", delta="Within Bounds" if res_norm < 2.78 else "Elevated Residual", delta_color="normal" if res_norm < 2.78 else "inverse")

    # 3. Interactive Spatial Subsystem Status Map (Plotly 2D/3D Diesel Schematic)
    st.subheader("Automotive Diesel Spatial Topology (11 Subsystems)")
    st.write("Click on any subsystem in the interactive schematic or table below to inspect real-time telemetry:")

    # Map subsystems to layout coordinates for schematic plot
    subsystem_coords = [
        {"x": 1.0, "y": 4.0, "z": 2.0, "name": "Common Rail System", "sensor": "RailPressure"},
        {"x": 3.0, "y": 3.0, "z": 1.5, "name": "Turbocharger", "sensor": "MAP"},
        {"x": 1.5, "y": 3.5, "z": 2.5, "name": "Intake Manifold", "sensor": "MAP"},
        {"x": 3.5, "y": 2.5, "z": 1.0, "name": "Exhaust Manifold", "sensor": "ExTemp"},
        {"x": 2.5, "y": 4.5, "z": 2.0, "name": "EGR Valve Assembly", "sensor": "TempEGR"},
        {"x": 2.0, "y": 3.0, "z": 3.0, "name": "Cylinder Head & Valvetrain", "sensor": "EngRPM"},
        {"x": 2.0, "y": 2.0, "z": 2.0, "name": "Engine Block & Crankcase", "sensor": "EngRPM"},
        {"x": 2.0, "y": 0.8, "z": 1.0, "name": "Oil Sump & Lubrication", "sensor": "Speed"},
        {"x": 0.5, "y": 5.0, "z": 1.5, "name": "Air Filter & MAF Sensor", "sensor": "MAF"},
        {"x": 0.8, "y": 2.5, "z": 2.0, "name": "Charge Air Intercooler", "sensor": "MAF"},
        {"x": 0.5, "y": 3.8, "z": 2.2, "name": "High-Pressure Fuel Pump", "sensor": "InjPrs"},
    ]

    # Build Plotly 3D Spatial Representation
    df_topo = pd.DataFrame(subsystem_coords)
    
    # Calculate health status per subsystem
    statuses = []
    values_disp = []
    
    for _, row in df_topo.iterrows():
        sig = row["sensor"]
        z_val = signals.get(sig, 0.0)
        cal = DIESEL_PHYSICAL_CALIBRATION.get(sig, {})
        
        if view_mode == "Engineering Physical Units":
            p_val = z_val * cal.get("std", 1.0) + cal.get("mean", 0.0) if cal else z_val
            unit = cal.get("unit", "")
            values_disp.append(f"{p_val:.1f} {unit}")
        else:
            values_disp.append(f"{z_val:+.2f} Z")

        # Status check
        if abs(z_val) > 2.5:
            statuses.append("Fault / Abnormal")
        elif abs(z_val) > 1.5:
            statuses.append("Watch Level")
        else:
            statuses.append("Normal")

    df_topo["Status"] = statuses
    df_topo["Current Reading"] = values_disp

    fig_3d = px.scatter_3d(
        df_topo,
        x="x", y="y", z="z",
        text="name",
        color="Status",
        color_discrete_map={"Normal": "#00d4ff", "Watch Level": "#ffaa00", "Fault / Abnormal": "#ff4b4b"},
        size_max=20,
        hover_data=["sensor", "Current Reading", "Status"]
    )
    fig_3d.update_traces(marker=dict(size=12, line=dict(width=2, color="white")), textposition="top center")
    fig_3d.update_layout(
        title="3D Spatial Engine Architecture & Telemetry Nodes",
        height=500,
        template="plotly_dark",
        scene=dict(
            xaxis=dict(showticklabels=False, title="Engine Width (X)"),
            yaxis=dict(showticklabels=False, title="Engine Length (Y)"),
            zaxis=dict(showticklabels=False, title="Engine Height (Z)"),
        ),
        margin=dict(l=10, r=10, t=40, b=10)
    )
    st.plotly_chart(fig_3d, use_container_width=True)

    # 4. Subsystems Detail Table
    st.markdown("##### Subsystem Condition Directory (11 Components)")
    df_display = pd.DataFrame(DIESEL_SUBSYSTEMS)
    df_display["Current Reading"] = values_disp
    df_display["Condition"] = statuses
    st.dataframe(df_display[["name", "sensor", "typical", "Current Reading", "Condition", "desc"]], use_container_width=True)
