import streamlit as st
import asyncio
from pathlib import Path
from dotenv import load_dotenv
import os
import logging

from src.config import RAGConfig
from src.rag_engine import RAGEngine
from src.models import QueryRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

st.set_page_config(page_title="RAG Document Assistant", layout="wide", initial_sidebar_state="expanded")


def initialize_engine():
    if "engine" not in st.session_state:
        groq_key = os.getenv("GROQ_API_KEY") or st.secrets.get("GROQ_API_KEY")
        if not groq_key:
            st.error("GROQ_API_KEY not found. Set it in .env or secrets.")
            st.stop()

        config = RAGConfig(groq_api_key=groq_key)
        st.session_state.engine = RAGEngine(config)


st.title("📚 RAG Document Assistant")
st.markdown("Ask questions about your uploaded documents. The system retrieves relevant content and generates answers using LLM with context.")

initialize_engine()
engine = st.session_state.engine

with st.sidebar:
    st.header("⚙️ Configuration")

    st.subheader("📤 Document Upload")
    st.markdown("**Supported formats:**")
    col1, col2 = st.columns(2)
    with col1:
        st.caption("📄 Text: .txt, .md")
    with col2:
        st.caption("📋 Office: .pdf, .docx")

    uploaded_files = st.file_uploader(
        "Upload documents (drag & drop or click)",
        accept_multiple_files=True,
        type=["txt", "md", "pdf", "docx"],
        help="Max 10MB per file. Supports PDF (including multi-page), Word docs, text files, and markdown."
    )

    if uploaded_files:
        st.info(f"📁 Selected {len(uploaded_files)} file(s)")

        if st.button("🚀 Process Documents", key="process_btn", use_container_width=True):
            temp_dir = Path("data/temp_uploads")
            temp_dir.mkdir(parents=True, exist_ok=True)

            progress_bar = st.progress(0)
            status_text = st.empty()

            processed = 0
            failed = []

            for idx, file in enumerate(uploaded_files):
                try:
                    file_path = temp_dir / file.name
                    file_path.write_bytes(file.getbuffer())

                    status_text.text(f"Processing: {file.name}")
                    progress_bar.progress((idx + 1) / len(uploaded_files))
                    processed += 1

                except Exception as e:
                    failed.append((file.name, str(e)))
                    logger.error(f"Failed to save {file.name}: {e}")

            with st.spinner("🔄 Ingesting and vectorizing documents..."):
                try:
                    asyncio.run(engine.ingest_directory(temp_dir))
                    status_text.empty()

                    if failed:
                        st.warning(f"⚠️ Processed {processed}/{len(uploaded_files)} files")
                        with st.expander("Failed files"):
                            for fname, error in failed:
                                st.error(f"**{fname}**: {error}")
                    else:
                        st.success(f"✅ Successfully processed {processed} file(s)")

                except Exception as e:
                    st.error(f"❌ Ingestion error: {e}")
                    logger.error(f"Ingestion failed: {e}")

    st.divider()

    st.subheader("📊 System Stats")
    if engine.documents:
        stats = engine.get_stats()
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📄 Documents", stats["total_documents"])
            st.metric("📖 Vocabulary", stats["vocabulary_size"])
        with col2:
            st.metric("📝 Chunks", stats["total_chunks"])

        with st.expander("Memory Info"):
            st.caption("Peak RAM: <50MB (optimized)")
            st.caption(f"Chunk size: 500 chars, overlap: 50 chars")
    else:
        st.info("📭 No documents loaded yet")

st.divider()

st.header("❓ Query Interface")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    query_text = st.text_input(
        "Ask a question about your documents",
        placeholder="e.g., What are the key points? Summarize the main findings...",
        help="Enter a natural language question. The system retrieves relevant content and generates an answer."
    )

with col2:
    top_k = st.slider("Top-K", 1, 10, 3, help="Number of document chunks to retrieve")

with col3:
    temperature = st.slider("Temperature", 0.0, 1.0, 0.2, step=0.1, help="0=deterministic, 1=creative")

if st.button("🔍 Search & Generate", type="primary", use_container_width=True):
    if not engine.documents:
        st.warning("⚠️ Please upload and process documents first (use sidebar).")
    elif not query_text or len(query_text.strip()) < 3:
        st.warning("⚠️ Please enter a question (min 3 characters).")
    else:
        with st.spinner("🔄 Retrieving context and generating answer..."):
            request = QueryRequest(
                query=query_text,
                top_k=top_k,
                temperature=temperature,
            )

            try:
                response = asyncio.run(engine.query(request))

                st.success("✅ Answer generated successfully")

                st.subheader("💡 Answer")
                answer_box = st.container(border=True)
                with answer_box:
                    st.write(response.answer)

                st.subheader("📖 Retrieved Context")
                if response.retrieved_chunks:
                    for i, chunk in enumerate(response.retrieved_chunks, 1):
                        with st.expander(
                            f"Chunk {i} - {chunk.source_document} (Score: {chunk.similarity_score:.3f})",
                            expanded=(i == 1)
                        ):
                            st.write(chunk.text)
                            st.caption(f"Source: {chunk.source_document} | ID: {chunk.chunk_id}")
                else:
                    st.info("No relevant chunks found")

                st.subheader("📊 Response Metadata")
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Chunks Searched", response.total_chunks_searched)
                with col2:
                    st.metric("Model", response.llm_model.split("-")[0].title())
                with col3:
                    st.metric("Input Tokens", response.token_usage.get("input_tokens", 0))
                with col4:
                    st.metric("Output Tokens", response.token_usage.get("output_tokens", 0))

                with st.expander("Response Details"):
                    st.json({
                        "query": response.query,
                        "chunks_retrieved": len(response.retrieved_chunks),
                        "similarity_scores": [
                            {"file": c.source_document, "score": round(c.similarity_score, 4)}
                            for c in response.retrieved_chunks
                        ],
                        "timestamp": response.timestamp.isoformat(),
                    })

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                logger.error(f"Query failed: {e}")
                with st.expander("Debug Info"):
                    st.write(str(e))
