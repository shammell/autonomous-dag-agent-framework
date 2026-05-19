from pydantic import BaseModel, ConfigDict, Field
from typing import List
from datetime import datetime
import uuid


class Chunk(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier")
    text: str = Field(..., min_length=1, max_length=2000)
    start_char: int = Field(..., ge=0)
    end_char: int = Field(..., ge=0)
    source_document: str = Field(..., description="Parent document filename")


class Document(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    doc_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier")
    filename: str
    content: str
    chunks: List[Chunk] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    file_size_bytes: int
