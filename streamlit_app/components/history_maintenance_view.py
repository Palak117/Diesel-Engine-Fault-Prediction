"""History & Maintenance Work Orders component for Streamlit adaptation."""

from __future__ import annotations

import streamlit as st
import pandas as pd
from backend.database import utc_now_iso
from backend.services.physical_units import DIESEL_PHYSICAL_CALIBRATION
from streamlit_app.utils import get_model_service, get_database_manager


def render_history_maintenance_view():
    st.header("History & Maintenance Work Orders")
    st.caption("Work Order Lifecycle Management, Post-Repair Verification Gates & Historical Telemetry Log")

    ml = get_model_service()
    db = get_database_manager()

    engines = db.list_engines()
    engine_ids = [e["engine_id"] for e in engines] if engines else ["ENG-001"]

    col1, col2 = st.columns([1, 1])
    with col1:
        selected_engine = st.selectbox("Select Engine", options=engine_ids, key="maint_eng")
    with col2:
        status_filter = st.selectbox("Status Filter", options=["All Statuses", "Open", "In Progress", "Resolved"])

    # 1. Fetch Maintenance Tickets
    _, records = db.list_maintenance(engine_id=selected_engine, limit=50)
    
    if status_filter != "All Statuses":
        records = [r for r in records if r.get("status") == status_filter]

    st.subheader(f"Maintenance Tickets for {selected_engine} ({len(records)} tickets)")

    if records:
        # Table summary
        df_rec = pd.DataFrame(records)
        cols_to_show = ["id", "status", "priority", "fault_code", "verification_status", "created_at", "technician_notes"]
        available_cols = [c for c in cols_to_show if c in df_rec.columns]
        st.dataframe(df_rec[available_cols], use_container_width=True)

        # Work Order Management & Post-Repair Verification Action Card
        st.markdown("---")
        st.subheader("Work Order Actions & Post-Repair Verification Gate")

        open_tickets = [r for r in records if r.get("status") in ("Open", "In Progress")]
        
        if open_tickets:
            ticket_options = {t["id"]: f"Ticket #{t['id']} — {t.get('fault_code', 'Active Anomaly')} [{t.get('status')}] (Priority: {t.get('priority')})" for t in open_tickets}
            target_ticket_id = st.selectbox("Select Active Ticket to Update / Verify", options=list(ticket_options.keys()), format_func=lambda x: ticket_options[x])
            
            selected_ticket = next((t for t in open_tickets if t["id"] == target_ticket_id), None)
            
            action_tab1, action_tab2 = st.tabs(["Update Ticket Status", "Execute Post-Repair Sensor Verification"])

            with action_tab1:
                st.write("**Direct Ticket Status Update:**")
                new_status = st.selectbox("Target Status", options=["Open", "In Progress", "Resolved"], index=1 if selected_ticket.get("status") == "In Progress" else 0)
                new_notes = st.text_area("Technician Notes", value=selected_ticket.get("technician_notes", "") or "")

                if st.button("Apply Status Update", type="primary"):
                    try:
                        updated = db.update_maintenance(
                            record_id=target_ticket_id,
                            status=new_status,
                            technician_notes=new_notes
                        )
                        st.success(f"Ticket #{target_ticket_id} status updated to '{new_status}' successfully.")
                        st.rerun()
                    except ValueError as err:
                        st.error(f"❌ **Safety Guard Blocked:** {err}")
                        st.info("💡 Under AutoGuard AI safety rules, a ticket can only be marked 'Resolved' after executing a successful Post-Repair Sensor Verification test.")

            with action_tab2:
                st.write("**Post-Repair Verification Workflow:**")
                st.markdown(
                    r"After replacing or cleaning a faulty component (e.g. EGR valve flush, sensor recalibration), "
                    r"submit a test sensor reading to verify health restoration. Only a clean diagnostic test "
                    r"with zero abnormal sensors and $\|r\|_2 < 2.78$ can certify the repair."
                )

                repair_notes = st.text_input("Technician Repair Notes", "Replaced sensor / cleaned valve. Post-repair diagnostic test executed.")
                test_type = st.radio("Verification Telemetry Source", ["Healthy Operating Baseline (Clear Fault)", "Simulated Residual Anomaly (Failed Repair)"], horizontal=True)

                if st.button("Submit Post-Repair Test & Verify Ticket", type="primary"):
                    with st.spinner("Analyzing post-maintenance telemetry..."):
                        if "Healthy" in test_type:
                            test_signals = ml.sample_sequences["Healthy"]["steps"][0] if ml.sample_sequences else {s: 0.0 for s in REQUIRED_SIGNALS}
                        else:
                            # Intentionally faulty
                            test_signals = dict(ml.sample_sequences["Healthy"]["steps"][0] if ml.sample_sequences else {s: 0.0 for s in REQUIRED_SIGNALS})
                            test_signals["MAP"] = -3.5
                            test_signals["MAF"] = -3.2

                        # Run prediction
                        pred_res = ml.predict_with_context(context_rows=[], latest_signals=test_signals)
                        cond = pred_res["condition"]
                        res_norm = pred_res["health_residual_norm"]
                        abn_count = len(pred_res.get("sensor_diagnostics", {}).get("abnormal_sensors", []))

                        # Insert reading and prediction
                        new_reading_id = db.insert_sensor_reading(
                            engine_id=selected_engine,
                            signals=test_signals,
                            source="post_maintenance_verification",
                            input_mode="standardized_zscore",
                            raw_inputs=test_signals,
                            converted_signals=test_signals,
                        )
                        new_pred_id, _ = db.insert_prediction_and_maintenance(
                            engine_id=selected_engine,
                            reading_id=new_reading_id,
                            pred_payload=pred_res,
                            maint_payload=None,
                        )

                        # Check gate
                        if cond == "Healthy" and abn_count == 0 and res_norm < 2.78:
                            verdict = "Verified Restored"
                            db.record_maintenance_verification(
                                record_id=target_ticket_id,
                                verification_reading_id=new_reading_id,
                                verification_prediction_id=new_pred_id,
                                verification_status=verdict,
                                verification_details=f"Post-repair test confirmed restoration. Binary fault prob={pred_res['fault_probability']:.1%}, residual={res_norm:.2f}."
                            )
                            db.update_maintenance(record_id=target_ticket_id, status="Resolved", technician_notes=repair_notes)
                            st.success(f"✅ **Verdict: Verified Restored!** Ticket #{target_ticket_id} has been safely resolved.")
                            st.rerun()
                        else:
                            verdict = "Verification Failed - Anomaly Still Present"
                            db.record_maintenance_verification(
                                record_id=target_ticket_id,
                                verification_reading_id=new_reading_id,
                                verification_prediction_id=new_pred_id,
                                verification_status=verdict,
                                verification_details=f"Post-repair test failed. Residual anomaly norm={res_norm:.2f}, condition={cond}."
                            )
                            st.error(f"❌ **Verdict: {verdict}.** Ticket remains Open / In Progress. Resolution is withheld until telemetry normalizes.")
                            st.rerun()
        else:
            st.success(f"No open work orders for engine `{selected_engine}`. All maintenance records are resolved.")
    else:
        st.info(f"No maintenance records found for engine `{selected_engine}`.")

    # 2. Historical Telemetry Log
    st.markdown("---")
    st.subheader(f"Historical Sensor Readings Log ({selected_engine})")
    recent_readings = db.get_recent_readings(selected_engine, limit=20)
    if recent_readings:
        df_readings = []
        for r in recent_readings:
            row = {"id": r["id"], "recorded_at": r["recorded_at"], "source": r["source"], "input_mode": r.get("input_mode", "standardized_zscore")}
            row.update({k: round(v, 2) for k, v in r["signals"].items() if k in ["EngRPM", "MAP", "MAF", "TempEGR", "ExTemp"]})
            df_readings.append(row)
        st.dataframe(pd.DataFrame(df_readings), use_container_width=True)
    else:
        st.info("No recorded telemetry available.")
