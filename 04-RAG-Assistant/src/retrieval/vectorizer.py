from typing import List, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


class TFIDFVectorizer:
    def __init__(self, max_features: int = 5000):
        self.max_features = max_features
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.is_fitted = False

    def fit(self, texts: List[str]) -> None:
        """
        Build TF-IDF vocabulary from texts.

        Args:
            texts: List of text documents
        """
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            ngram_range=(1, 2),
            stop_words='english',
            sublinear_tf=True,
        )
        self.vectorizer.fit(texts)
        self.is_fitted = True

    def transform(self, texts: List[str]) -> np.ndarray:
        """
        Transform texts to TF-IDF vectors (sparse).

        Args:
            texts: List of texts to transform

        Returns:
            Sparse matrix or dense array
        """
        if not self.is_fitted or self.vectorizer is None:
            raise ValueError("Vectorizer not fitted. Call fit() first.")

        vectors = self.vectorizer.transform(texts)
        return vectors.toarray() if hasattr(vectors, 'toarray') else vectors

    def fit_transform(self, texts: List[str]) -> np.ndarray:
        """
        Fit vocabulary and transform texts in one step.

        Args:
            texts: List of texts

        Returns:
            Dense array of TF-IDF vectors shape (N, max_features)
        """
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            ngram_range=(1, 2),
            stop_words='english',
            sublinear_tf=True,
        )
        vectors = self.vectorizer.fit_transform(texts)
        self.is_fitted = True
        return vectors.toarray() if hasattr(vectors, 'toarray') else vectors

    def get_feature_names(self) -> Optional[np.ndarray]:
        """Get vocabulary feature names."""
        if self.vectorizer is None:
            return None
        return np.array(self.vectorizer.get_feature_names_out())

    def get_vocabulary_size(self) -> int:
        """Return vocabulary size."""
        if self.vectorizer is None or not self.is_fitted:
            return 0
        return len(self.vectorizer.get_feature_names_out())
