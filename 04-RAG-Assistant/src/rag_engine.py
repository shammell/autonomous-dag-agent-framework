import asyncio
from pathlib import Path
from typing import List
from src.config import RAGConfig
from src.models import QueryRequest, QAResponse, RetrievedChunk, Document, Chunk
from src.ingestion import FileParser, TextChunker
from src.retrieval import TFIDFVectorizer, NumpyVectorStore
from src.generation import GroqClient, build_rag_prompt


class RAGEngine:
    def __init__(self, config: RAGConfig):
        self.config = config
        self.parser = FileParser(max_file_size_mb=config.max_file_size_mb)
        self.chunker = TextChunker(
            chunk_size=config.chunk_size,
            overlap=config.chunk_overlap,
        )
        self.vectorizer = TFIDFVectorizer(max_features=config.max_features)
        self.vector_store = NumpyVectorStore()
        self.llm_client = GroqClient(
            api_key=config.groq_api_key,
            model=config.groq_model,
        )
        self.all_chunks: List[Chunk] = []
        self.documents: List[Document] = []

    async def ingest_directory(self, directory_path: Path) -> None:
        """
        Ingest all supported files from directory (.txt, .md, .pdf, .docx).

        Steps:
        1. Parse files
        2. Chunk text
        3. Vectorize chunks
        4. Store in vector_store
        """
        if not directory_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory_path}")

        file_paths = (
            list(directory_path.glob('*.txt')) +
            list(directory_path.glob('*.md')) +
            list(directory_path.glob('*.pdf')) +
            list(directory_path.glob('*.docx'))
        )

        if not file_paths:
            print(f"No supported files found in {directory_path}")
            return

        documents, errors = await self.parser.parse_files_concurrent(file_paths, max_concurrent=3)

        if errors:
            for file_path, error in errors:
                print(f"Warning: Failed to parse {file_path.name}: {error}")

        all_texts = []
        for doc in documents:
            if doc:
                chunks = self.chunker.chunk_text(doc.content, doc.doc_id, doc.filename)
                doc.chunks = chunks
                self.documents.append(doc)
                self.all_chunks.extend(chunks)
                all_texts.extend([c.text for c in chunks])

        if not all_texts:
            print("No chunks created after processing documents")
            return

        print(f"Created {len(all_texts)} chunks from {len(documents)} documents")

        embeddings = self.vectorizer.fit_transform(all_texts)
        self.vector_store.add_vectors(embeddings, self.all_chunks)

        print(f"Vectorized {self.vector_store.size()} chunks")

    async def query(self, request: QueryRequest) -> QAResponse:
        """
        Execute full RAG pipeline.

        Steps:
        1. Vectorize query
        2. Search vector_store
        3. Retrieve top-k chunks
        4. Build RAG prompt
        5. Call LLM
        """
        if self.vector_store.size() == 0:
            raise RuntimeError("No documents ingested. Call ingest_directory() first.")

        query_vector = self.vectorizer.transform([request.query])[0]

        search_results = self.vector_store.search(query_vector, k=request.top_k)

        retrieved_chunks = []
        chunk_texts = []

        for idx, score, metadata in search_results:
            chunk = self.all_chunks[idx]
            retrieved_chunks.append(
                RetrievedChunk(
                    chunk_id=metadata["chunk_id"],
                    text=chunk.text,
                    source_document=metadata["source_document"],
                    similarity_score=score,
                )
            )
            chunk_texts.append(chunk.text)

        system_prompt = build_rag_prompt(request.query, chunk_texts)

        llm_response = await self.llm_client.generate_answer(
            system_prompt=system_prompt,
            user_query=request.query,
            temperature=request.temperature,
            max_tokens=self.config.llm_max_tokens,
        )

        response = QAResponse(
            query=request.query,
            answer=llm_response["answer"],
            retrieved_chunks=retrieved_chunks,
            total_chunks_searched=self.vector_store.size(),
            llm_model=self.config.groq_model,
            token_usage=llm_response["usage"],
        )

        return response

    def get_stats(self) -> dict:
        """Return system statistics."""
        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.all_chunks),
            "vocabulary_size": self.vectorizer.get_vocabulary_size(),
        }
