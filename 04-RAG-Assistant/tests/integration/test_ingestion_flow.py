import pytest
import asyncio
from pathlib import Path
from src.ingestion import FileParser, TextChunker
from src.retrieval import TFIDFVectorizer, NumpyVectorStore


@pytest.mark.asyncio
async def test_parse_txt_file():
    fixture_path = Path("tests/fixtures/sample.txt")
    parser = FileParser()
    doc = await parser.parse_file(fixture_path)

    assert doc is not None
    assert doc.filename == "sample.txt"
    assert len(doc.content) > 0
    assert doc.file_size_bytes > 0


@pytest.mark.asyncio
async def test_parse_md_file():
    fixture_path = Path("tests/fixtures/sample.md")
    parser = FileParser()
    doc = await parser.parse_file(fixture_path)

    assert doc is not None
    assert doc.filename == "sample.md"
    assert len(doc.content) > 0


@pytest.mark.asyncio
async def test_parse_invalid_file():
    parser = FileParser()
    with pytest.raises(FileNotFoundError):
        await parser.parse_file(Path("nonexistent.txt"))


@pytest.mark.asyncio
async def test_ingestion_to_vectorization():
    fixture_path = Path("tests/fixtures/sample.txt")
    parser = FileParser()
    doc = await parser.parse_file(fixture_path)

    chunker = TextChunker(chunk_size=200, overlap=20)
    chunks = chunker.chunk_text(doc.content, doc.doc_id, doc.filename)

    assert len(chunks) > 1

    chunk_texts = [c.text for c in chunks]
    vectorizer = TFIDFVectorizer(max_features=100)
    embeddings = vectorizer.fit_transform(chunk_texts)

    assert embeddings.shape[0] == len(chunks)
    assert embeddings.shape[1] > 0


@pytest.mark.asyncio
async def test_vector_store_operations():
    fixture_path = Path("tests/fixtures/sample.txt")
    parser = FileParser()
    doc = await parser.parse_file(fixture_path)

    chunker = TextChunker()
    chunks = chunker.chunk_text(doc.content, doc.doc_id, doc.filename)

    chunk_texts = [c.text for c in chunks]
    vectorizer = TFIDFVectorizer()
    embeddings = vectorizer.fit_transform(chunk_texts)

    store = NumpyVectorStore()
    store.add_vectors(embeddings, chunks)

    assert store.size() == len(chunks)

    query_text = "RAG retrieval"
    query_vector = vectorizer.transform([query_text])[0]
    results = store.search(query_vector, k=3)

    assert len(results) <= 3
    for idx, score, metadata in results:
        assert -1.0 <= score <= 1.0
