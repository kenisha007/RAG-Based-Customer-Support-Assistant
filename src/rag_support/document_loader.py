from pathlib import Path

from langchain_core.documents import Document


def load_pdf(path: str | Path) -> list[Document]:
    """Load a PDF into LangChain document objects with page metadata."""
    pdf_path = Path(path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    try:
        from langchain_community.document_loaders import PyPDFLoader
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    loader = PyPDFLoader(str(pdf_path))
    documents = loader.load()
    for doc in documents:
        doc.metadata["source"] = str(pdf_path)
    return documents

