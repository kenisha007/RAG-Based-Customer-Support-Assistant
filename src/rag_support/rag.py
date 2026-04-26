from langchain_core.documents import Document

from .config import settings


SYSTEM_PROMPT = """You are a customer support assistant.
Answer only from the provided knowledge base context.
If the context is insufficient, say that the issue should be escalated to a human support agent.
Keep the answer concise, polite, and action-oriented.
"""


def format_context(documents: list[Document]) -> str:
    blocks = []
    for doc in documents:
        source = doc.metadata.get("source", "knowledge-base")
        page = doc.metadata.get("page", "n/a")
        blocks.append(f"Source: {source}, page: {page}\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)


def generate_answer(query: str, documents: list[Document]) -> str:
    """Generate an answer using retrieved chunks as context."""
    if settings.rag_mode == "local":
        if not documents:
            return "I could not find enough information in the knowledge base to answer this."
        best = documents[0]
        source = best.metadata.get("source", "knowledge base")
        page = best.metadata.get("page", "n/a")
        snippet = " ".join(best.page_content.split())
        if len(snippet) > 900:
            snippet = snippet[:900].rsplit(" ", 1)[0] + "..."
        return (
            "Based on the knowledge base, the most relevant information I found is: "
            f"{snippet}\n\nSource: {source}, page: {page}."
        )

    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required for answer generation.")

    llm = ChatOpenAI(model=settings.openai_model, temperature=0.1)
    context = format_context(documents)
    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Knowledge base context:\n{context}\n\n"
        f"Customer question:\n{query}\n\n"
        "Answer:"
    )
    response = llm.invoke(prompt)
    return response.content
