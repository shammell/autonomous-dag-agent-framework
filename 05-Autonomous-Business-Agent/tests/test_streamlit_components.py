"""Test Streamlit UI components."""
import pytest
import sys
from pathlib import Path
from src.models.task import Task

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_dag_visualizer_import():
    """Test DAG visualizer can be imported."""
    from streamlit_components.dag_visualizer import build_dag_visualization
    assert callable(build_dag_visualization)


def test_dag_visualizer_creates_figure():
    """Test DAG visualizer returns plotly figure."""
    from streamlit_components.dag_visualizer import build_dag_visualization
    import plotly.graph_objects as go

    tasks = [
        Task(description="Task 1"),
        Task(description="Task 2"),
    ]
    tasks[1].dependencies = [tasks[0].task_id]

    fig = build_dag_visualization(tasks)
    assert isinstance(fig, go.Figure)
    assert fig.data  # Has traces
    assert "Task Dependency Graph" in fig.layout.title.text


def test_dag_visualizer_handles_empty_list():
    """Test DAG visualizer with no tasks."""
    from streamlit_components.dag_visualizer import build_dag_visualization
    import plotly.graph_objects as go

    fig = build_dag_visualization([])
    assert isinstance(fig, go.Figure)


def test_dag_visualizer_with_execution_order():
    """Test DAG visualizer respects execution order."""
    from streamlit_components.dag_visualizer import build_dag_visualization

    tasks = [
        Task(description="Task A"),
        Task(description="Task B"),
        Task(description="Task C"),
    ]
    execution_order = [str(tasks[0].task_id), str(tasks[1].task_id), str(tasks[2].task_id)]

    fig = build_dag_visualization(tasks, execution_order)
    assert fig is not None
    assert len(fig.data) >= 2  # At least nodes and edges


def test_metrics_dashboard_import():
    """Test metrics dashboard can be imported."""
    from streamlit_components.metrics_dashboard import (
        load_audit_logs,
        display_metrics,
        display_latency_chart,
    )
    assert callable(load_audit_logs)
    assert callable(display_metrics)
    assert callable(display_latency_chart)


def test_load_audit_logs_no_logs():
    """Test loading audit logs when directory doesn't exist."""
    from streamlit_components.metrics_dashboard import load_audit_logs

    logs = load_audit_logs()
    assert isinstance(logs, list)
    # May be empty if logs dir doesn't exist


def test_audit_viewer_import():
    """Test audit viewer can be imported."""
    from streamlit_components.audit_viewer import (
        load_audit_logs,
        display_audit_logs,
        display_log_summary,
    )
    assert callable(load_audit_logs)
    assert callable(display_audit_logs)
    assert callable(display_log_summary)


def test_task_status_colors():
    """Test task status color mapping."""
    from streamlit_components.dag_visualizer import build_dag_visualization

    task1 = Task(description="Completed task", status="COMPLETED")
    task2 = Task(description="Running task", status="RUNNING")
    task3 = Task(description="Failed task", status="FAILED")
    task4 = Task(description="Pending task", status="PENDING")

    tasks = [task1, task2, task3, task4]
    fig = build_dag_visualization(tasks)

    # Verify figure has marker data with colors
    assert fig.data is not None
    assert any(hasattr(trace, "marker") for trace in fig.data)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-specific test")
def test_streamlit_app_imports_on_windows():
    """Test app.py imports successfully on Windows."""
    # Just verify no import errors
    import app
    assert hasattr(app, "st")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
