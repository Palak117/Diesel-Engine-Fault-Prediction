"""AutoGuard AI V2 — Streamlit Community Cloud Application Entrypoint.

Official Title:
Machine Learning-Based Diesel Engine Fault Prediction and Predictive Maintenance
"""

from __future__ import annotations

import sys
from pathlib import Path
import streamlit as st

# Configure system paths to allow direct import of backend and src
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from streamlit_app.utils import get_model_service, get_database_manager
from streamlit_app.components.diagnostic_workbench import render_diagnostic_workbench
from streamlit_app.components.forecasting_view import render_forecasting_view
from streamlit_app.components.digital_twin_view import render_digital_twin_view
from streamlit_app.components.history_maintenance_view import render_history_maintenance_view
from streamlit_app.components.analytics_audit_view import render_analytics_audit_view

# Streamlit Page Configuration
st.set_page_config(
    page_title="AutoGuard AI — Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling
st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #00d4ff;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #94a3b8;
        margin-bottom: 1.5rem;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)


def main():
    # 1. Sidebar Navigation
    with st.sidebar:
        st.markdown("## 🛡️ AutoGuard AI")
        st.markdown("**Predictive Maintenance System**")
        st.caption("Euro-VI Automotive Diesel Engine Condition Monitoring & Fault Isolation")
        st.markdown("---")

        page = st.radio(
            "System Navigation",
            options=[
                "Diagnostic Workbench",
                "Future Forecasting",
                "Digital Twin",
                "History & Maintenance",
                "Analytics & Audit",
            ],
            index=0,
        )

        st.markdown("---")
        st.markdown("### ⚙️ System Status")
        
        # Verify models loaded
        ml = get_model_service()
        db = get_database_manager()
        
        if ml.loaded:
            st.success("● ML Models: **Online**\n- Binary MLP V2\n- Multiclass MLP V2\n- Ridge Forecaster")
        else:
            st.error("● ML Models: Offline")

        st.caption(f"Database: `{db.db_path.name}`")
        st.caption(f"Engines Registered: **{len(db.list_engines())}**")

        st.markdown("---")
        st.markdown("### 🎓 Academic Specifications")
        st.caption(
            "• **Binary Screening:** 89.24% Acc\n"
            "• **10-Class Isolation:** 77.60% Acc\n"
            "• **Physics Residual:** Normal < 2.78\n"
            "• **Forecasting:** +1, +3, +5, +10 steps\n"
            "• **Sensors Calibrated:** 17 Primary Channels"
        )

    # 2. Page Header
    st.markdown('<div class="main-title">AutoGuard AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting</div>',
        unsafe_allow_html=True,
    )

    # 3. View Routing
    if page == "Diagnostic Workbench":
        render_diagnostic_workbench()
    elif page == "Future Forecasting":
        render_forecasting_view()
    elif page == "Digital Twin":
        render_digital_twin_view()
    elif page == "History & Maintenance":
        render_history_maintenance_view()
    elif page == "Analytics & Audit":
        render_analytics_audit_view()


if __name__ == "__main__":
    main()
