import streamlit as st
import pandas as pd
from pathlib import Path
import json
from typing import List, Dict


def load_audit_logs(max_logs: int = None) -> List[Dict]:
    """Load JSONL audit logs."""
    log_dir = Path("logs")
    if not log_dir.exists():
        return []

    log_files = sorted(log_dir.glob("execution_*.jsonl"), reverse=True)
    if not log_files:
        return []

    logs = []
    with open(log_files[0], "r") as f:
        for line in f:
            try:
                logs.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    return logs[:max_logs] if max_logs else logs


def display_audit_logs():
    """Display filterable audit log viewer."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        st.info("📝 No audit logs available. Run a workflow first.")
        return

    # Convert to DataFrame
    df = pd.DataFrame(audit_logs)

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        phase_filter = st.multiselect(
            "Phase",
            options=sorted(df["phase"].unique().tolist()) if "phase" in df.columns else [],
            default=None
        )

    with col2:
        json_filter = st.radio("JSON Parse Status", ["All", "Success Only", "Failures Only"])

    with col3:
        if len(df) <= 5:
            max_rows = len(df)
            st.caption(f"Showing all {max_rows} row(s)")
        else:
            max_rows = st.slider("Show last N rows", 1, len(df), min(50, len(df)))

    # Apply filters
    filtered_df = df.copy()

    if phase_filter:
        filtered_df = filtered_df[filtered_df["phase"].isin(phase_filter)]

    if json_filter == "Success Only":
        filtered_df = filtered_df[filtered_df.get("json_parse_success", True) == True]
    elif json_filter == "Failures Only":
        filtered_df = filtered_df[filtered_df.get("json_parse_success", True) == False]

    # Sort by timestamp descending and limit
    if "timestamp" in filtered_df.columns:
        filtered_df = filtered_df.sort_values("timestamp", ascending=False)

    filtered_df = filtered_df.tail(max_rows)

    # Display columns
    display_cols = [col for col in filtered_df.columns if col not in ["timestamp", "json_error_trace"]]

    st.dataframe(
        filtered_df[display_cols],
        width="stretch",
        height=400
    )

    # Expandable error details
    if "json_error_trace" in filtered_df.columns:
        with st.expander("📋 Error Details"):
            error_df = filtered_df[filtered_df["json_error_trace"].notna()][["step_index", "json_error_trace"]]
            if not error_df.empty:
                for idx, row in error_df.iterrows():
                    st.code(row["json_error_trace"], language="text")


def display_log_summary():
    """Display overall log statistics."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        return

    df = pd.DataFrame(audit_logs)

    col1, col2, col3 = st.columns(3)

    with col1:
        if "phase" in df.columns:
            phase_counts = df["phase"].value_counts().to_dict()
            st.metric("Phases", len(phase_counts), help=f"Unique phases: {list(phase_counts.keys())}")

    with col2:
        if "json_parse_success" in df.columns:
            parse_fails = (df["json_parse_success"] == False).sum()
            st.metric("Parse Errors", parse_fails, help="Failed JSON parsing attempts")

    with col3:
        if "memory_rss_mb" in df.columns:
            max_mem = df["memory_rss_mb"].max()
            st.metric("Max Memory", f"{max_mem:.1f}MB", help="Peak memory usage")
