from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from uuid import UUID, uuid4
from datetime import datetime


class Task(BaseModel):
    """Atomic unit of work in the DAG."""
    task_id: UUID = Field(default_factory=uuid4)
    description: str = Field(..., min_length=5, max_length=500)
    dependencies: List[UUID] = Field(default_factory=list)
    status: Literal["PENDING", "RUNNING", "COMPLETED", "FAILED"] = "PENDING"
    result: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class DAGPlan(BaseModel):
    """Complete execution plan with dependency graph."""
    goal: str
    tasks: List[Task]
    execution_order: Optional[List[UUID]] = None
    is_valid: bool = False
    validation_errors: List[str] = Field(default_factory=list)
