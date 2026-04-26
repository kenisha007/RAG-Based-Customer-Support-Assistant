from .config import settings


def build_embedding_model():
    """Create the embedding model used by ChromaDB."""
    try:
        from langchain_openai import OpenAIEmbeddings
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required for embedding generation.")
    return OpenAIEmbeddings(model=settings.embedding_model)

