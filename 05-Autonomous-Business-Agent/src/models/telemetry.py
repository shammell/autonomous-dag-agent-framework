from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime
from uuid import UUID


class ExecutionStep(BaseModel):
    """Single step audit entry (JSONL row)."""
    task_id: UUID
    step_index: int
    phase: Literal["THOUGHT", "TOOL_CALL", "OBSERVATION", "FINAL_ANSWER"]
    latency_ms: float
    context_size_chars: int
    context_tokens_estimate: int
    context_compression_ratio: Optional[float] = None
    json_parse_success: bool
    json_error_trace: Optional[str] = None
    memory_rss_mb: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
