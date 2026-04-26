from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
import argparse
import json
import mimetypes
import os
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path(__file__).resolve().parent / "static"
DATA = ROOT / "data"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rag_support.chunking import chunk_documents
from src.rag_support.config import settings
from src.rag_support.document_loader import load_pdf
from src.rag_support.graph import answer_query
from src.rag_support.vector_store import build_vector_store


def json_default(value):
    if hasattr(value, "value"):
        return value.value
    if hasattr(value, "__dict__"):
        return value.__dict__
    return str(value)


def ingest_pdf(pdf_path: Path) -> dict:
    documents = load_pdf(pdf_path)
    chunks = chunk_documents(documents)
    build_vector_store(chunks)
    return {
        "pages": len(documents),
        "chunks": len(chunks),
        "file": str(pdf_path.relative_to(ROOT)),
        "mode": settings.rag_mode,
    }


def parse_multipart(body: bytes, content_type: str) -> tuple[str, bytes]:
    marker = "boundary="
    if marker not in content_type:
        raise ValueError("Missing multipart boundary.")

    boundary_value = content_type.split(marker, 1)[1].split(";", 1)[0].strip().strip('"')
    boundary = ("--" + boundary_value).encode()
    for part in body.split(boundary):
        if b"Content-Disposition" not in part:
            continue
        header_blob, _, file_blob = part.partition(b"\r\n\r\n")
        if not file_blob:
            continue
        headers = header_blob.decode("utf-8", errors="ignore")
        disposition = next(
            (line for line in headers.splitlines() if line.lower().startswith("content-disposition:")),
            headers,
        )
        filename = "knowledge_base.pdf"
        for item in disposition.split(";"):
            item = item.strip()
            if item.startswith("filename="):
                filename = item.split("=", 1)[1].strip().strip('"') or filename
        file_bytes = file_blob
        if file_bytes.endswith(b"\r\n"):
            file_bytes = file_bytes[:-2]
        if not file_bytes:
            raise ValueError("Uploaded file was empty.")
        return filename, file_bytes
    raise ValueError("No uploaded file found.")


class Handler(BaseHTTPRequestHandler):
    server_version = "RAGSupportUI/1.0"

    def log_message(self, fmt, *args):
        return

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, default=json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = unquote(self.path.split("?", 1)[0])
        if route == "/api/status":
            pdf = DATA / "knowledge_base.pdf"
            self.send_json(
                {
                    "mode": settings.rag_mode,
                    "pdf_exists": pdf.exists(),
                    "pdf_size": pdf.stat().st_size if pdf.exists() else 0,
                    "local_index_exists": settings.local_index_path.exists(),
                    "project": ROOT.name,
                }
            )
            return

        if route in {"/", "/index.html"}:
            self.send_file(STATIC / "index.html")
            return

        candidate = (STATIC / route.lstrip("/")).resolve()
        if STATIC in candidate.parents:
            self.send_file(candidate)
            return
        self.send_error(404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)

            if self.path == "/api/ask":
                payload = json.loads(body.decode("utf-8"))
                query = payload.get("query", "").strip()
                if not query:
                    self.send_json({"error": "Query is required."}, 400)
                    return
                state = answer_query(query)
                docs = state.get("retrieved_docs", [])
                sources = [
                    {
                        "source": doc.metadata.get("source", "knowledge-base"),
                        "page": doc.metadata.get("page", "n/a"),
                        "preview": " ".join(doc.page_content.split())[:260],
                    }
                    for doc in docs[:4]
                ]
                self.send_json(
                    {
                        "query": state["query"],
                        "answer": state["answer"],
                        "intent": state["route"].intent,
                        "confidence": round(state["route"].confidence, 3),
                        "escalated": state["route"].should_escalate,
                        "reason": state["route"].reason,
                        "ticket": state.get("ticket"),
                        "sources": sources,
                    }
                )
                return

            if self.path == "/api/ingest":
                content_type = self.headers.get("Content-Type", "")
                if content_type.startswith("multipart/form-data"):
                    filename, file_bytes = parse_multipart(body, content_type)
                    if not filename.lower().endswith(".pdf"):
                        self.send_json({"error": "Please upload a PDF file."}, 400)
                        return
                    DATA.mkdir(exist_ok=True)
                    pdf_path = DATA / "knowledge_base.pdf"
                    pdf_path.write_bytes(file_bytes)
                else:
                    pdf_path = DATA / "knowledge_base.pdf"
                    if not pdf_path.exists():
                        self.send_json({"error": "data/knowledge_base.pdf was not found."}, 400)
                        return
                self.send_json({"ok": True, **ingest_pdf(pdf_path)})
                return

            self.send_error(404)
        except Exception as exc:
            traceback.print_exc()
            self.send_json({"error": str(exc)}, 500)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RAG Support Assistant web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"RAG Support Assistant UI running at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
