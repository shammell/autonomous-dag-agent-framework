from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime


class ToolResult(BaseModel):
    """Result from tool execution."""
    tool_name: str
    status: Literal["success", "error"]
    output: Optional[str] = None
    error_message: Optional[str] = None
    execution_time_ms: float


class ReActState(BaseModel):
    """State snapshot for ReAct loop iteration."""
    step_index: int
    phase: Literal["THOUGHT", "TOOL_CALL", "OBSERVATION", "FINAL_ANSWER"]
    thought: Optional[str] = None
    tool_name: Optional[str] = None
    tool_input: Optional[dict] = None
    observation: Optional[str] = None
    final_answer: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    context_tokens_estimate: int = 0
    context_pruned: bool = False

    json_parse_error: Optional[str] = None
    recovery_attempt: int = 0
