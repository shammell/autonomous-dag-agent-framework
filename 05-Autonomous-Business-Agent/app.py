import streamlit as st
import json
from pathlib import Path
from typing import List, Dict
import plotly.graph_objects as go
import pandas as pd
from streamlit_components.dag_visualizer import build_dag_visualization
from streamlit_components.metrics_dashboard import display_metrics, display_latency_chart, display_memory_chart, display_phase_distribution
from streamlit_components.audit_viewer import display_audit_logs, display_log_summary

st.set_page_config(page_title="Autonomous Business Agent", layout="wide", initial_sidebar_state="expanded")

st.sidebar.title("⚙️ Agent Control")
page = st.sidebar.radio("Navigation", ["📊 Dashboard", "🎯 Launcher", "📝 Audit Logs"])

# Dashboard view
if page == "📊 Dashboard":
    st.title("🚀 Autonomous Business Agent")

    tab1, tab2, tab3 = st.tabs(["DAG Graph", "Metrics", "Execution"])

    with tab1:
        st.subheader("Task Dependency Graph")

        from src.models.task import Task

        # Demo DAG
        demo_tasks = [
            Task(description="Search AI startup market trends"),
            Task(description="Analyze financial projections"),
            Task(description="Compare competitor pricing"),
        ]
        demo_tasks[1].dependencies = [demo_tasks[0].task_id]
        demo_tasks[2].dependencies = [demo_tasks[0].task_id, demo_tasks[1].task_id]

        fig = build_dag_visualization(demo_tasks)
        st.plotly_chart(fig, width="stretch")

        col1, col2 = st.columns(2)
        with col1:
            st.info("**Status Legend:**\n🟩 Completed | 🟨 Running | 🟥 Failed | 🟦 Pending")
        with col2:
            st.caption("Hover over nodes for details. Edges show dependencies.")

    with tab2:
        st.subheader("Key Metrics")
        display_metrics()

        col1, col2 = st.columns(2)
        with col1:
            display_latency_chart()
        with col2:
            display_memory_chart()

        display_phase_distribution()

    with tab3:
        st.subheader("Execution Summary")
        display_log_summary()

# Launcher view
elif page == "🎯 Launcher":
    st.title("Launch Workflow")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Define Workflow")

        preset = st.radio("Template", ["AI Market Analysis", "Custom"], horizontal=True)

        if preset == "AI Market Analysis":
            goal = "Analyze market opportunities for AI startups"
            t1 = "Search for AI startup market trends and growth rates"
            t2 = "Analyze financial projections for AI SaaS companies"
            t3 = "Compare competitor pricing models in AI space"
        else:
            goal = st.text_input("Business Goal")
            t1 = st.text_area("Task 1", height=80)
            t2 = st.text_area("Task 2", height=80)
            t3 = st.text_area("Task 3", height=80)

        if preset == "AI Market Analysis":
            st.write(f"**Goal:** {goal}")
            st.write(f"**Task 1:** {t1}")
            st.write(f"**Task 2:** {t2}")
            st.write(f"**Task 3:** {t3}")

    with col2:
        st.subheader("Configuration")
        import os
        mock_mode = st.checkbox("Mock Mode", value=True, help="No API key needed")
        use_real_search = st.checkbox("Real Search", value=False, help="Use DuckDuckGo")

    if st.button("🚀 Launch", type="primary", width="stretch"):
        st.success("✅ Workflow launched!")
        st.info("Run `python src/main.py` or `streamlit run app.py --logger.level=error` to see execution")

# Audit Logs view
elif page == "📝 Audit Logs":
    st.title("Audit Log Viewer")

    display_audit_logs()
