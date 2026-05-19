import pytest
import numpy as np
from src.retrieval import TFIDFVectorizer


class TestVectorizer:
    def test_fit_and_transform(self):
        texts = ["hello world", "hello there", "world peace"]
        vectorizer = TFIDFVectorizer(max_features=100)

        vectorizer.fit(texts)
        vectors = vectorizer.transform(texts)

        assert vectors.shape[0] == 3
        assert vectors.shape[1] <= 100

    def test_fit_transform(self):
        texts = ["machine learning", "deep learning", "learning algorithms"]
        vectorizer = TFIDFVectorizer(max_features=50)

        vectors = vectorizer.fit_transform(texts)

        assert vectors.shape[0] == 3
        assert vectors.shape[1] <= 50
        assert vectorizer.is_fitted

    def test_vocabulary_size(self):
        texts = ["test one", "test two", "test three"]
        vectorizer = TFIDFVectorizer(max_features=100)
        vectorizer.fit(texts)

        vocab_size = vectorizer.get_vocabulary_size()
        assert vocab_size > 0
        assert vocab_size <= 100

    def test_transform_before_fit_raises(self):
        vectorizer = TFIDFVectorizer()
        with pytest.raises(ValueError):
            vectorizer.transform(["test"])

    def test_single_document(self):
        texts = ["single document"]
        vectorizer = TFIDFVectorizer(max_features=50)
        vectors = vectorizer.fit_transform(texts)

        assert vectors.shape[0] == 1
