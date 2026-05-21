import json
import os
from pathlib import Path
from datetime import datetime
from uuid import UUID
from ..models.telemetry import ExecutionStep
from ..models.react_state import ReActState
from .memory_tracker import MemoryTracker


class ExecutionAuditor:
    """Atomic JSONL telemetry logger."""

    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.memory_tracker = MemoryTracker()

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        self.log_path = self.log_dir / f"execution_{timestamp}.jsonl"

    async def log_step(self, task_id: UUID, state: ReActState):
        """Write single JSONL row atomically."""
        from datetime import datetime
        latency_ms = (datetime.utcnow() - state.timestamp).total_seconds() * 1000

        context_size = state.context_tokens_estimate * 4  # chars from tokens

        step = ExecutionStep(
            task_id=task_id,
            step_index=state.step_index,
            phase=state.phase,
            latency_ms=latency_ms,
            context_size_chars=context_size,
            context_tokens_estimate=state.context_tokens_estimate,
            context_compression_ratio=None,
            json_parse_success=state.json_parse_error is None,
            json_error_trace=state.json_parse_error,
            memory_rss_mb=self.memory_tracker.get_current_usage_mb(),
        )

        # Atomic write: temp file + os.replace
        tmp_path = self.log_path.with_suffix(".tmp")
        with open(tmp_path, "a", encoding="utf-8") as f:
            f.write(step.model_dump_json() + "\n")

        # Atomic rename (POSIX guarantees)
        tmp_path.replace(self.log_path)
