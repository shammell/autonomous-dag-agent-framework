# Streamlit Dashboard Guide

Interactive UI for the Autonomous Business Agent with DAG visualization, real-time metrics, and audit log inspection.

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

## Features

### 📊 Dashboard Tab

**DAG Visualization**
- Interactive task dependency graph (networkx + plotly)
- Color-coded nodes: Green (completed) | Yellow (running) | Red (failed) | Blue (pending)
- Hover for task details (ID, status, description)
- Hierarchical layout shows execution flow

**Key Metrics**
- Average Latency (ms)
- Peak Memory Usage (MB)
- Total Execution Steps
- JSON Parse Success Rate (%)

**Charts**
- Latency Timeline: Step-by-step execution speed
- Memory Usage: Peak and trend over execution
- Phase Distribution: Count of THOUGHT/TOOL_CALL/OBSERVATION/FINAL_ANSWER steps

### 🎯 Launcher Tab

**Quick Templates**
- AI Market Analysis (default preset)
- Custom workflow builder

**Configuration**
- Mock Mode toggle (no API key required)
- Real Search toggle (use DuckDuckGo)

**Workflow Definition**
- Business goal text area
- Task 1, 2, 3 descriptions
- Dependency selection per task

### 📝 Audit Logs Tab

**Log Viewer**
- Filter by phase (THOUGHT, TOOL_CALL, OBSERVATION, etc.)
- Filter by parse status (success/failures)
- Configurable row limit (5-100)

**Log Summary**
- Unique phases count
- JSON parse error count
- Max memory reached

**Expandable Error Details**
- View full JSON parse error traces for debugging

## Architecture

```
app.py
├── Pages
│   ├── Dashboard (DAG + Metrics + Summary)
│   ├── Launcher (Workflow submission)
│   └── Audit Logs (JSONL inspection)
└── Components
    ├── streamlit_components/dag_visualizer.py (networkx graph)
    ├── streamlit_components/metrics_dashboard.py (KPI charts)
    └── streamlit_components/audit_viewer.py (log filtering)
```

## Usage Workflow

1. **Launch Streamlit**
   ```bash
   streamlit run app.py
   ```

2. **Visualize DAG** (Dashboard → DAG Graph tab)
   - See demo 3-task workflow with dependencies

3. **Run Workflow** (Launcher tab)
   - Choose preset or enter custom tasks
   - Click "🚀 Launch" (spawns background execution)

4. **Monitor Execution** (Dashboard → Metrics tab)
   - Watch real-time latency/memory charts
   - Check phase distribution

5. **Inspect Results** (Audit Logs tab)
   - Filter by phase/status
   - View error traces

## Data Integration

### JSONL Audit Log Format
```json
{"task_id": "uuid", "step_index": 0, "phase": "THOUGHT", "latency_ms": 42.3, "memory_rss_mb": 18.5, "json_parse_success": true, "timestamp": "2024-12-15T10:30:45"}
```

App automatically reads latest log from `logs/execution_*.jsonl`

### Integration with CLI

Run agent simultaneously:
```bash
# Terminal 1: CLI mode
python src/main.py -i

# Terminal 2: Streamlit UI
streamlit run app.py
```

Both write to same JSONL log → UI auto-refreshes

## Configuration

### Environment Variables
```bash
GROQ_API_KEY=your-key-here  # For real mode
MOCK_MODE=true              # Toggle mock LLM
USE_REAL_SEARCH=false       # Toggle DuckDuckGo
```

### Streamlit Config (`~/.streamlit/config.toml`)
```toml
[client]
showErrorDetails = true

[logger]
level = "error"

[theme]
primaryColor = "#3399ff"
```

## Performance

- DAG graph rendering: <500ms (50 nodes)
- Metrics calculation: <100ms
- Audit log filtering: <200ms (1000 rows)
- Memory overhead: ~15MB

## Limitations

- No real-time live updates (refresh required)
- No task cancelation UI
- Dashboard shows demo DAG (not live execution)
- Launcher doesn't integrate with CLI (UI-only for now)

## Troubleshooting

**"No audit logs found"**
- Run `python src/main.py` first to generate `logs/execution_*.jsonl`

**Graphs not rendering**
- Install plotly: `pip install plotly>=5.17.0`

**Import errors**
- Verify working directory: `cd /path/to/05-Autonomous-Business-Agent`

## Future Enhancements

- [ ] Live execution state (WebSocket sync with CLI)
- [ ] Task cancelation + re-run buttons
- [ ] Interactive workflow builder (drag-drop DAG editor)
- [ ] Result caching + comparison view
- [ ] Export reports (PDF, JSON)
- [ ] Multi-workflow dashboard (timeline view)

## Development

### Add Custom Visualization
```python
# In streamlit_components/custom_viz.py
def display_custom_chart():
    import plotly.graph_objects as go
    fig = go.Figure(...)
    st.plotly_chart(fig, use_container_width=True)

# In app.py
from streamlit_components.custom_viz import display_custom_chart
display_custom_chart()
```

### Extend Audit Viewer
```python
# Filter by custom field
def filter_by_tool(logs: List[Dict]):
    return [log for log in logs if log.get("tool") == "MarketSearchTool"]
```

## License

MIT
