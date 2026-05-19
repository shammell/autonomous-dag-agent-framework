#!/usr/bin/env python3
"""
RAG Assistant Demo - Command Line Interface
"""

import asyncio
from pathlib import Path
from dotenv import load_dotenv
import os

from src.config import RAGConfig
from src.rag_engine import RAGEngine
from src.models import QueryRequest


async def main():
    load_dotenv()

    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        print("❌ GROQ_API_KEY not found in .env")
        return

    config = RAGConfig(groq_api_key=groq_key)
    engine = RAGEngine(config)

    print("🚀 RAG Assistant - CLI Demo")
    print("-" * 50)

    doc_dir = Path("data/documents")
    if not doc_dir.exists():
        print(f"📁 Creating {doc_dir}")
        doc_dir.mkdir(parents=True, exist_ok=True)

    fixture_dir = Path("tests/fixtures")
    if fixture_dir.exists():
        print(f"📄 Loading fixtures from {fixture_dir}")
        await engine.ingest_directory(fixture_dir)
    else:
        print(f"⚠️  No fixtures found. Upload files to {doc_dir}")
        return

    stats = engine.get_stats()
    print(f"\n✅ Ingestion Complete:")
    print(f"   Documents: {stats['total_documents']}")
    print(f"   Chunks: {stats['total_chunks']}")
    print(f"   Vocabulary: {stats['vocabulary_size']}")

    print("\n" + "=" * 50)
    print("Ask questions (type 'exit' to quit):")
    print("=" * 50 + "\n")

    while True:
        query = input("Q: ").strip()

        if query.lower() == "exit":
            print("👋 Goodbye!")
            break

        if not query:
            continue

        try:
            request = QueryRequest(query=query, top_k=3, temperature=0.2)
            response = await engine.query(request)

            print(f"\n📖 Answer:")
            print(response.answer)

            print(f"\n🔍 Retrieved {len(response.retrieved_chunks)} chunks:")
            for i, chunk in enumerate(response.retrieved_chunks, 1):
                print(f"  [{i}] {chunk.source_document} (Score: {chunk.similarity_score:.3f})")
                print(f"      {chunk.text[:100]}...")

            print(f"\n📊 Tokens - Input: {response.token_usage['input_tokens']}, "
                  f"Output: {response.token_usage['output_tokens']}")
            print("\n" + "-" * 50 + "\n")

        except Exception as e:
            print(f"❌ Error: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())
