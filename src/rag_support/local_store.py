from pathlib import Path
import pickle

from langchain_core.documents import Document

from .config import settings


def save_local_index(chunks: list[Document], path: str | Path | None = None) -> None:
    """Persist a local TF-IDF index so the demo can run without API quota."""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    index_path = Path(path or settings.local_index_path)
    texts = [chunk.page_content for chunk in chunks]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(texts)
    payload = {"chunks": chunks, "vectorizer": vectorizer, "matrix": matrix}
    with index_path.open("wb") as handle:
        pickle.dump(payload, handle)


def retrieve_local(query: str, k: int | None = None) -> list[tuple[Document, float]]:
    """Retrieve chunks with local TF-IDF cosine similarity."""
    try:
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    if not settings.local_index_path.exists():
        raise RuntimeError(
            "Local index not found. Run: python -m src.rag_support.cli ingest data/knowledge_base.pdf"
        )

    with settings.local_index_path.open("rb") as handle:
        payload = pickle.load(handle)

    vectorizer = payload["vectorizer"]
    matrix = payload["matrix"]
    chunks: list[Document] = payload["chunks"]
    query_vector = vectorizer.transform([query])
    scores = cosine_similarity(query_vector, matrix).ravel()
    top_k = k or settings.top_k
    ranked_indexes = scores.argsort()[::-1][:top_k]

    return [(chunks[index], float(scores[index])) for index in ranked_indexes if scores[index] > 0]

