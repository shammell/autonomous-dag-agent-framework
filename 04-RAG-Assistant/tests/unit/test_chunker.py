import pytest
from src.ingestion import TextChunker


class TestChunker:
    def test_chunk_size_constraint(self):
        chunker = TextChunker(chunk_size=100, overlap=10)
        text = "This is a test. " * 20
        chunks = chunker.chunk_text(text, "doc1", "test.txt")

        for chunk in chunks:
            assert len(chunk.text) <= 100, f"Chunk exceeds size: {len(chunk.text)}"

    def test_chunk_overlap(self):
        chunker = TextChunker(chunk_size=50, overlap=10)
        text = "a" * 200
        chunks = chunker.chunk_text(text, "doc1", "test.txt")

        assert len(chunks) > 1

    def test_empty_text(self):
        chunker = TextChunker()
        chunks = chunker.chunk_text("", "doc1", "test.txt")
        assert len(chunks) == 0

    def test_single_sentence(self):
        chunker = TextChunker(chunk_size=500, overlap=50)
        text = "This is a single sentence."
        chunks = chunker.chunk_text(text, "doc1", "test.txt")

        assert len(chunks) >= 1
        assert chunks[0].text.strip() == text

    def test_chunk_metadata(self):
        chunker = TextChunker()
        text = "First sentence. Second sentence."
        chunks = chunker.chunk_text(text, "doc1", "test.txt")

        for chunk in chunks:
            assert chunk.source_document == "test.txt"
            assert chunk.chunk_id is not None
            assert chunk.start_char >= 0
            assert chunk.end_char > chunk.start_char
