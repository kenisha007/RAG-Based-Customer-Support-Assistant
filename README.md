# RAG-Based Customer Support Assistant

This repository contains a complete internship submission for a RAG-based customer support assistant using PDF ingestion, chunking, embeddings, ChromaDB retrieval, LangGraph orchestration, conditional routing, and human-in-the-loop escalation.

## Generated Deliverables

- `outputs/HLD_RAG_Customer_Support_Assistant.pdf`
- `outputs/LLD_RAG_Customer_Support_Assistant.pdf`
- `outputs/Technical_Documentation_RAG_Customer_Support_Assistant.pdf`
- Editable source documents in `docs/`
- Working project scaffold in `src/rag_support/`

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

By default the project runs in local demo mode, so it does not need OpenAI quota. Put a customer support PDF in `data/knowledge_base.pdf`, then run:

```bash
python -m src.rag_support.cli ingest data/knowledge_base.pdf
python -m src.rag_support.cli ask "How do I reset my password?"
```

To use OpenAI embeddings and LLM answers, set `RAG_MODE=openai` and add `OPENAI_API_KEY` in `.env`.

## Run the Web UI

```bash
python web/server.py --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

The web UI supports PDF upload, ingestion, animated retrieval status, chat answers, routing metadata, confidence, and retrieved source previews.

## Project Structure

```text
src/rag_support/
  cli.py              Command-line interface
  config.py           Runtime settings
  document_loader.py  PDF loading
  chunking.py         Text splitting
  embeddings.py       Embedding model setup
  vector_store.py     ChromaDB persistence and retrieval
  local_store.py      Local TF-IDF fallback retriever
  routing.py          Intent, confidence, and escalation logic
  hitl.py             Human-in-the-loop ticket handling
  graph.py            LangGraph workflow
  rag.py              RAG answer generation
web/
  server.py           Lightweight browser API and static server
  static/             Animated frontend website
```

## Regenerate PDFs

```bash
python scripts/build_pdfs.py
```
