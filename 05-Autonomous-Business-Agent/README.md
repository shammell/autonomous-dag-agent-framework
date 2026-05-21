# Autonomous Business Agent

Production-grade multi-step business workflow execution engine with DAG task planning, ReAct state machine, and self-healing JSON parsing. Features professional ANSI-colored CLI with automatic Windows 10+ Virtual Terminal Processing support.

## Features

- **DAG Task Planning** - Topological sort with cycle detection (Kahn's algorithm)
- **ReAct State Machine** - Thought → Tool → Action → Observation loop with isolated state per task
- **Self-Healing JSON Parser** - 4-stage fallback for malformed LLM output
- **Memory Budget Enforcement** - <40MB RAM with tracemalloc monitoring
- **Structured Telemetry** - JSONL atomic writes with step indices, latencies, context compression
- **Async Tools** - MarketSearchTool (DuckDuckGo), FinancialAnalyzer (safe eval)
- **Context Window Pruning** - Rolling window keeps last 2000 tokens (~8K chars)
- **Professional CLI** - ANSI color-coded execution trace with live telemetry
- **Streamlit Dashboard** - Interactive DAG visualization, real-time metrics, audit log inspector
- **Windows Support** - Automatic Virtual Terminal Processing (VTP) + colorama fallback

## Quick Start

### Install

```bash
pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
# Edit .env with Groq API key (or use mock mode)
```

### Run

```bash
# Mock mode (no API key needed)
MOCK_MODE=true python src/main.py

# Real mode (requires GROQ_API_KEY)
MOCK_MODE=false python src/main.py

# Real search (requires duckduckgo-search)
USE_REAL_SEARCH=true python src/main.py

# Interactive mode (prompt for goals and tasks)
python src/main.py --interactive

# Streamlit UI (DAG visualization + metrics)
streamlit run app.py
```

### Test

```bash
pytest tests/ -v --cov=src
```

## Architecture

### Core Models

- **Task** - UUID, description, dependencies, status, result
- **DAGPlan** - Goal, task graph, execution order, validation
- **ReActState** - Phase, thought, tool, observation, context metadata
- **ExecutionStep** - JSONL telemetry row (latency, memory, tokens)

### Planning Engine

**PlanManager** uses Kahn's topological sort (O(V+E)):
1. Build adjacency lists from task dependencies
2. DFS cycle detection (fails if circular deps found)
3. Topological sort produces execution order
4. Validate all dependencies exist

### Execution Loop

**ReActExecutor** runs state machine (max 15 steps, 120s timeout):

```
THOUGHT: LLM generates reasoning + tool choice
  ↓
TOOL_CALL: Execute tool (or FinalAnswer to terminate)
  ↓
OBSERVATION: Capture output/error
  ↓
[Check context window → prune if >12K chars]
  ↓
[Check memory → raise if >40MB]
  ↓
[Log step to JSONL]
  ↓
[Repeat or finish]
```

### Tools

| Tool | Input | Output | Safe |
|------|-------|--------|------|
| MarketSearchTool | `{"query": "..."}` | Search results | Mock/Real |
| FinancialAnalyzer | `{"expression": "..."}` | Numeric result | Sandbox (eval whitelist) |
| FinalAnswer | `{"answer": "..."}` | Terminal | N/A |

### Telemetry

JSONL format (one row per step):
```json
{"task_id": "uuid", "step_index": 5, "phase": "TOOL_CALL", "latency_ms": 42.3, "memory_rss_mb": 18.5, ...}
```

Atomic writes (temp file + os.replace) prevent corruption.

## Memory Budget (<40MB)

```
Python baseline            ~15 MB
Pydantic models            ~2 MB
DAG structures             ~3 MB
ReAct state + history      ~5 MB
Tool execution buffers     ~3 MB
Telemetry/logging          ~1 MB
Groq API buffers           ~5 MB
Reserve                    ~5 MB
────────────────────────
Total                     ~40 MB
```

Monitor with `tracemalloc` + `psutil`.

## Configuration

### Environment Variables

- `GROQ_API_KEY` - Groq API key (required for real mode)
- `GROQ_MODEL` - Model name (default: `llama-3.3-70b-versatile`)
- `MOCK_MODE` - Use mock LLM (default: `true`)
- `USE_REAL_SEARCH` - Use real DuckDuckGo (default: `false`)
- `MAX_MEMORY_MB` - Memory budget (default: `40`)
- `LOG_DIR` - Audit log directory (default: `logs`)

### JSON Response Format

LLM must output valid JSON:
```json
{
  "thought": "Deep reasoning about next step",
  "tool": "MarketSearchTool|FinancialAnalyzer|FinalAnswer",
  "tool_input": {"key": "value"}
}
```

Self-healer fixes common errors (trailing commas, unquoted keys, comments).

## Testing

```bash
# All tests
pytest tests/ -v

# Single test file
pytest tests/test_dag_planning.py -v

# Coverage
pytest tests/ --cov=src --cov-report=html

# Watch mode (with pytest-watch)
ptw tests/ -- -v
```

### Test Coverage

- **DAG Planning** (8 tests) - Topological sort, cycle detection, edge cases
- **JSON Healer** (6 tests) - Markdown extraction, trailing commas, comments
- **Context Manager** (5 tests) - Pruning, compression ratio, preservation
- **ReAct Executor** (4 tests) - Happy path, JSON recovery, error handling, max steps
- **Tools** (5 tests) - Mock search, safe eval, injection protection

## Performance

- Topological sort: <100ms for 1000 tasks
- JSON healing: <1ms per attempt
- Context pruning: <5ms
- Tool execution: ~100-500ms (depends on tool)

## Known Limitations

- No distributed execution (single-threaded async)
- No result caching (redundant tool calls re-executed)
- No task prioritization (strict topological order)
- No inter-task communication (results not propagated)
- Mock LLM returns fixed response (not adaptive)

## Future Enhancements

- Streamlit UI (task visualization, audit log viewer)
- Task result caching + dependency propagation
- Distributed execution (multi-worker DAG executor)
- Real-time progress streaming
- Pluggable LLM backends (OpenAI, Anthropic, etc.)

## Windows Terminal Color Support

The CLI automatically enables ANSI color support on Windows 10+ using two mechanisms:

### 1. Virtual Terminal Processing (VTP) - Primary

Uses `ctypes` to enable Windows Console API flag `ENABLE_VIRTUAL_TERMINAL_PROCESSING`:
```python
kernel32.SetConsoleMode(handle, mode.value | 0x0004)
```

This works on **Windows 10 Build 10586+** and all newer versions.

### 2. Colorama - Fallback

If VTP initialization fails, falls back to `colorama` library which translates ANSI codes to Windows Console API calls. Ensures compatibility with older Windows versions.

**Location:** `src/main.py` lines 8-22

**Result:** Professional colored output on all platforms:
- 🟦 **Cyan** borders for planning phases
- 🟨 **Yellow** for running tasks  
- 🟩 **Green** for completions
- 🔴 **Red** for failures
- 🟣 **Magenta** for tool calls

## UI Components

### Streamlit Dashboard

Interactive web interface with three views:

1. **Dashboard** - DAG visualization with networkx + plotly, execution metrics, phase distribution
2. **Launcher** - Workflow submission with templates and configuration
3. **Audit Logs** - JSONL log inspection with filtering and error details

See [STREAMLIT_UI.md](STREAMLIT_UI.md) for full documentation.

## Development

```bash
# Install dev dependencies
pip install -r requirements.txt

# Create virtualenv
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Run all tests with coverage
pytest tests/ -v --cov=src --cov-report=term-missing

# Format code
black src/

# Type check
mypy src/ --ignore-missing-imports

# Start Streamlit UI
streamlit run app.py
```

## Known Issues Fixed

### ✅ State Contamination (Resolved)
- **Problem:** Every task returned cached answer from Task 1
- **Root Cause:** Mock LLM used global state, not task-aware logic
- **Solution:** Fresh conversation history per task + task-aware mock responses
- **Verification:** Each task now returns unique answers

### ✅ CLI Rendering (Resolved)
- **Problem:** Raw ANSI escape sequences showed instead of colors on Windows
- **Solution:** Implemented Virtual Terminal Processing via ctypes + colorama fallback
- **Result:** Professional colors render perfectly on Windows 10+

## License

MIT
