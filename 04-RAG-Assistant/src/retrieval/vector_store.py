from typing import List, Optional, Tuple
import numpy as np
from src.models import Chunk
from .similarity import cosine_similarity_batch, top_k_indices


class NumpyVectorStore:
    def __init__(self):
        self.vectors: Optional[np.ndarray] = None
        self.metadata: List[dict] = []

    def add_vectors(self, embeddings: np.ndarray, chunks: List[Chunk]) -> None:
        """
        Add new vectors and associated chunk metadata.

        Args:
            embeddings: Embedding matrix shape (N, D)
            chunks: List of Chunk objects (must match embeddings length)
        """
        if len(chunks) != embeddings.shape[0]:
            raise ValueError(f"Embedding count {embeddings.shape[0]} != chunk count {len(chunks)}")

        if self.vectors is None:
            self.vectors = embeddings
        else:
            self.vectors = np.vstack([self.vectors, embeddings])

        for chunk in chunks:
            self.metadata.append({
                "chunk_id": chunk.chunk_id,
                "source_document": chunk.source_document,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
            })

    def search(self, query_vector: np.ndarray, k: int = 3) -> List[Tuple[int, float, dict]]:
        """
        Search for top-k similar chunks.

        Args:
            query_vector: Query vector shape (D,)
            k: Number of results to return

        Returns:
            List of (index, similarity_score, metadata) tuples
        """
        if self.vectors is None or len(self.vectors) == 0:
            return []

        similarities = cosine_similarity_batch(query_vector, self.vectors)
        top_indices = top_k_indices(similarities, k)

        results = []
        for idx in top_indices:
            results.append((int(idx), float(similarities[idx]), self.metadata[idx]))

        return results

    def get_chunk_text(self, chunk_id: str) -> Optional[str]:
        """Retrieve chunk text by ID (requires storing in metadata)."""
        for meta in self.metadata:
            if meta.get("chunk_id") == chunk_id:
                return meta.get("text")
        return None

    def reset(self) -> None:
        """Clear all vectors and metadata."""
        self.vectors = None
        self.metadata = []

    def size(self) -> int:
        """Return number of stored vectors."""
        return len(self.metadata) if self.metadata else 0
