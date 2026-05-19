from pydantic import BaseModel, Field
from typing import List
from datetime import datetime


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    source_document: str
    similarity_score: float = Field(..., ge=-1.0, le=1.0)


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)
    temperature: float = Field(default=0.2, ge=0.0, le=1.0)


class QAResponse(BaseModel):
    query: str
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    total_chunks_searched: int
    llm_model: str
    token_usage: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)
