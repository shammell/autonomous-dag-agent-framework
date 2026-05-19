import pytest
import numpy as np
from src.retrieval import cosine_similarity_batch, top_k_indices


class TestSimilarity:
    def test_cosine_similarity_identical(self):
        query = np.array([1.0, 0.0, 0.0])
        chunks = np.array([[1.0, 0.0, 0.0]])

        scores = cosine_similarity_batch(query, chunks)
        assert np.isclose(scores[0], 1.0), "Identical vectors should have similarity 1.0"

    def test_cosine_similarity_orthogonal(self):
        query = np.array([1.0, 0.0, 0.0])
        chunks = np.array([[0.0, 1.0, 0.0]])

        scores = cosine_similarity_batch(query, chunks)
        assert np.isclose(scores[0], 0.0), "Orthogonal vectors should have similarity 0.0"

    def test_cosine_similarity_batch(self):
        query = np.array([1.0, 0.0])
        chunks = np.array([
            [1.0, 0.0],
            [0.0, 1.0],
            [1.0, 1.0],
        ])

        scores = cosine_similarity_batch(query, chunks)

        assert len(scores) == 3
        assert np.isclose(scores[0], 1.0)
        assert np.isclose(scores[1], 0.0)
        assert 0 < scores[2] < 1

    def test_top_k_indices(self):
        scores = np.array([0.1, 0.9, 0.5, 0.3])
        indices = top_k_indices(scores, k=2)

        assert len(indices) == 2
        assert indices[0] == 1 or indices[0] in [1, 2]
        assert indices[1] == 2 or indices[1] in [1, 2]

    def test_top_k_k_greater_than_length(self):
        scores = np.array([0.5, 0.3, 0.8])
        indices = top_k_indices(scores, k=10)

        assert len(indices) == 3
        assert indices[0] == 2

    def test_top_k_empty_scores(self):
        scores = np.array([])
        indices = top_k_indices(scores, k=3)

        assert len(indices) == 0
