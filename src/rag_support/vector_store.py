from langchain_core.documents import Document

from .config import settings
from .embeddings import build_embedding_model
from .local_store import retrieve_local, save_local_index


def build_vector_store(chunks: list[Document] | None = None):
    """Create or load the persistent Chroma vector store."""
    if settings.rag_mode == "local":
        if chunks:
            save_local_index(chunks)
        return None

    try:
        from langchain_chroma import Chroma
    except ImportError:
        try:
            from langchain_community.vectorstores import Chroma
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    embedding_model = build_embedding_model()
    if chunks:
        return Chroma.from_documents(
            documents=chunks,
            embedding=embedding_model,
            collection_name=settings.collection_name,
            persist_directory=str(settings.chroma_dir),
        )

    return Chroma(
        collection_name=settings.collection_name,
        embedding_function=embedding_model,
        persist_directory=str(settings.chroma_dir),
    )


def retrieve(query: str, k: int | None = None) -> list[tuple[Document, float]]:
    """Return documents with similarity scores from Chroma."""
    if settings.rag_mode == "local":
        return retrieve_local(query, k=k)

    store = build_vector_store()
    return store.similarity_search_with_relevance_scores(query, k=k or settings.top_k)
