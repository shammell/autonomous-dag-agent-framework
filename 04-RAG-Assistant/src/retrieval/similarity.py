import numpy as np


def cosine_similarity_batch(query: np.ndarray, chunks: np.ndarray) -> np.ndarray:
    """
    Compute cosine similarity between query and chunk vectors.

    Args:
        query: Query vector shape (D,)
        chunks: Chunk vectors shape (N, D)

    Returns:
        Similarity scores shape (N,) in range [-1, 1]
    """
    if chunks.ndim != 2 or query.ndim != 1:
        raise ValueError(f"Invalid shapes: query {query.shape}, chunks {chunks.shape}")

    dot_products = np.dot(chunks, query)

    query_norm = np.linalg.norm(query)
    chunk_norms = np.linalg.norm(chunks, axis=1)

    epsilon = 1e-8
    similarities = dot_products / (chunk_norms * query_norm + epsilon)

    return similarities


def top_k_indices(scores: np.ndarray, k: int = 3) -> np.ndarray:
    """
    Extract top-k indices by score using efficient partitioning.

    Args:
        scores: Score array shape (N,)
        k: Number of top items to return

    Returns:
        Indices of top-k scores in descending order
    """
    if len(scores) == 0:
        return np.array([], dtype=int)

    k = min(k, len(scores))

    if len(scores) <= k:
        return np.argsort(scores)[::-1]

    partition_indices = np.argpartition(scores, -k)[-k:]
    top_k = partition_indices[np.argsort(scores[partition_indices])[::-1]]

    return top_k
