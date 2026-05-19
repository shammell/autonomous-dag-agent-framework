from typing import List


def build_rag_prompt(query: str, retrieved_chunks: List[str]) -> str:
    """
    Build RAG system prompt with retrieved context.

    Args:
        query: User question
        retrieved_chunks: List of relevant text chunks

    Returns:
        System prompt string
    """
    context_text = "\n\n".join(
        [f"[Chunk {i+1}]: {chunk}" for i, chunk in enumerate(retrieved_chunks)]
    )

    system_prompt = f"""You are a precise document assistant. Answer the question using ONLY the provided context. If the context doesn't contain the answer, respond: "I cannot answer this based on the provided documents."

Context:
{context_text}

Question: {query}

Answer:"""

    return system_prompt
