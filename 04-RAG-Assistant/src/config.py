from pydantic_settings import BaseSettings
from pathlib import Path


class RAGConfig(BaseSettings):
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 3
    max_features: int = 5000
    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 500
    max_file_size_mb: int = 10
    max_total_chunks: int = 10000
    data_dir: Path = Path("./data/documents")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
