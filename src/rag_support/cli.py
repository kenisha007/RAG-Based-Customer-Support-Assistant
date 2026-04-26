import argparse
import json
from pathlib import Path

from .chunking import chunk_documents
from .document_loader import load_pdf
from .graph import answer_query
from .vector_store import build_vector_store


def ingest_command(pdf_path: str) -> None:
    documents = load_pdf(Path(pdf_path))
    chunks = chunk_documents(documents)
    build_vector_store(chunks)
    print(f"Ingested {len(documents)} pages into {len(chunks)} chunks.")


def ask_command(query: str) -> None:
    state = answer_query(query)
    payload = {
        "query": state["query"],
        "answer": state["answer"],
        "intent": state["route"].intent,
        "confidence": round(state["route"].confidence, 3),
        "escalated": state["route"].should_escalate,
        "reason": state["route"].reason,
    }
    if "ticket" in state:
        payload["ticket_id"] = state["ticket"].ticket_id
    print(json.dumps(payload, indent=2, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG customer support assistant")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest", help="Ingest a PDF knowledge base")
    ingest.add_argument("pdf_path")

    ask = subparsers.add_parser("ask", help="Ask a customer support question")
    ask.add_argument("query")

    args = parser.parse_args()
    if args.command == "ingest":
        ingest_command(args.pdf_path)
    elif args.command == "ask":
        ask_command(args.query)


if __name__ == "__main__":
    main()

