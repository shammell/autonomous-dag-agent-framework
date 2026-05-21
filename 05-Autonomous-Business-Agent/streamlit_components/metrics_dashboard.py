import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from pathlib import Path
import json
from typing import List, Dict


def load_audit_logs(max_logs: int = None) -> List[Dict]:
    """Load JSONL audit logs from latest execution."""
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


def display_metrics():
    """Display execution metrics in grid layout."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        st.warning("📊 No execution logs found")
        return

    # Extract metrics
    latencies = [log.get("latency_ms", 0) for log in audit_logs]
    memories = [log.get("memory_rss_mb", 0) for log in audit_logs]
    phases = [log.get("phase", "UNKNOWN") for log in audit_logs]
    parse_success = [log.get("json_parse_success", False) for log in audit_logs]

    # KPI Grid
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        st.metric("⏱️ Avg Latency", f"{avg_latency:.1f}ms", help="Average step execution time")

    with col2:
        peak_memory = max(memories) if memories else 0
        st.metric("💾 Peak Memory", f"{peak_memory:.1f}MB", help="Maximum RSS memory used")

    with col3:
        total_steps = len(audit_logs)
        st.metric("📋 Total Steps", total_steps, help="Total execution steps recorded")

    with col4:
        success_rate = (sum(parse_success) / len(parse_success) * 100) if parse_success else 0
        st.metric("✅ Parse Success", f"{success_rate:.1f}%", help="JSON parsing success rate")


def display_latency_chart():
    """Display latency over time."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        return

    df = pd.DataFrame(audit_logs)

    if "latency_ms" in df.columns:
        st.subheader("Latency Timeline")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=df["latency_ms"],
            mode="lines+markers",
            name="Latency",
            line=dict(color="rgb(99, 110, 250)", width=2),
            marker=dict(size=6)
        ))
        fig.update_layout(
            title="Execution Step Latencies",
            xaxis_title="Step",
            yaxis_title="Latency (ms)",
            height=300,
            hovermode="x unified"
        )
        st.plotly_chart(fig, width="stretch")


def display_memory_chart():
    """Display memory usage over time."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        return

    df = pd.DataFrame(audit_logs)

    if "memory_rss_mb" in df.columns:
        st.subheader("Memory Usage Timeline")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=df["memory_rss_mb"],
            mode="lines+markers",
            name="Memory",
            line=dict(color="rgb(239, 68, 68)", width=2),
            marker=dict(size=6),
            fill="tozeroy",
            fillcolor="rgba(239, 68, 68, 0.2)"
        ))
        # Add threshold line
        fig.add_hline(y=40, line_dash="dash", line_color="red", annotation_text="40MB Limit")
        fig.update_layout(
            title="Memory Usage (RSS)",
            xaxis_title="Step",
            yaxis_title="Memory (MB)",
            height=300,
            hovermode="x unified"
        )
        st.plotly_chart(fig, width="stretch")


def display_phase_distribution():
    """Display distribution of execution phases."""
    audit_logs = load_audit_logs()

    if not audit_logs:
        return

    df = pd.DataFrame(audit_logs)

    if "phase" in df.columns:
        st.subheader("Execution Phase Distribution")
        phase_counts = df["phase"].value_counts()

        fig = go.Figure(data=[
            go.Bar(
                x=phase_counts.index,
                y=phase_counts.values,
                marker=dict(color=["rgb(99, 110, 250)", "rgb(239, 68, 68)", "rgb(34, 197, 94)", "rgb(234, 179, 8)"][:len(phase_counts)])
            )
        ])
        fig.update_layout(
            title="Phase Execution Counts",
            xaxis_title="Phase",
            yaxis_title="Count",
            height=300,
            showlegend=False
        )
        st.plotly_chart(fig, width="stretch")
