import plotly.graph_objects as go
import networkx as nx
from typing import List, Dict
from src.models.task import Task


def build_dag_visualization(tasks: List[Task], execution_order: List[str] = None) -> go.Figure:
    """
    Build interactive DAG graph with execution order highlighting.

    Args:
        tasks: List of Task objects
        execution_order: List of task_ids in execution order (optional)

    Returns:
        Plotly figure with DAG visualization
    """
    G = nx.DiGraph()

    # Add nodes
    task_map = {str(task.task_id): task for task in tasks}
    for task in tasks:
        G.add_node(str(task.task_id))

    # Add edges (dependencies)
    for task in tasks:
        for dep_id in task.dependencies:
            G.add_edge(str(dep_id), str(task.task_id))

    # Layout using hierarchical positioning
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # If execution order provided, use custom positioning
    if execution_order:
        pos = {}
        for i, task_id in enumerate(execution_order):
            pos[task_id] = (i, 0)
        # Position pending tasks below
        pending = set(str(t.task_id) for t in tasks) - set(execution_order or [])
        for i, task_id in enumerate(pending):
            pos[task_id] = (i, -1)

    # Build edge trace
    edge_x, edge_y = [], []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        mode="lines",
        line=dict(width=2, color="rgba(125,125,125,0.5)"),
        hoverinfo="none",
        showlegend=False
    )

    # Build node trace with color coding
    node_x, node_y, node_text, node_color, node_size = [], [], [], [], []

    for node_id in G.nodes():
        x, y = pos[node_id]
        node_x.append(x)
        node_y.append(y)

        task = task_map.get(node_id)
        if task:
            short_desc = task.description[:20].replace("\n", " ")
            node_text.append(
                f"<b>{short_desc}</b><br>"
                f"Status: <b>{task.status}</b><br>"
                f"ID: {str(task.task_id)[:8]}..."
            )

            # Color by status
            if task.status == "COMPLETED":
                node_color.append("rgb(34, 197, 94)")  # Green
                node_size.append(25)
            elif task.status == "FAILED":
                node_color.append("rgb(239, 68, 68)")  # Red
                node_size.append(25)
            elif task.status == "RUNNING":
                node_color.append("rgb(234, 179, 8)")  # Yellow
                node_size.append(28)
            else:
                node_color.append("rgb(59, 130, 246)")  # Blue
                node_size.append(20)

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        hoverinfo="text",
        hovertext=node_text,
        marker=dict(size=node_size, color=node_color, line=dict(width=2, color="white")),
        text=[f"T{i}" for i in range(len(tasks))],
        textposition="middle center",
        textfont=dict(size=12, color="white"),
        showlegend=False
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        title="Task Dependency Graph",
        showlegend=False,
        hovermode="closest",
        margin=dict(b=20, l=5, r=5, t=50),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=600,
        plot_bgcolor="rgba(240,240,240,1)"
    )

    return fig
