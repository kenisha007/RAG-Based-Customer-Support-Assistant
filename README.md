# RAG Customer Support Assistant

A document-grounded support chatbot that answers questions from your own PDF knowledge base — with built-in confidence routing, intent classification, and human escalation when automation isn't certain enough.

No hallucinations from model memory. Every answer traces back to a chunk in your uploaded document.

---

## The Core Idea

Generic chatbots answer from training data, which means outdated knowledge, hallucinated policies, and no traceability. This system is different: you upload your own support documentation as a PDF, and every answer is retrieved from that document before being synthesized by the LLM.

When confidence is too low — or the intent signals a sensitive situation — the system creates a human escalation ticket instead of guessing.

---

## Architecture at a Glance

```
User Question
      │
      ▼
 Intent Classifier
      │
      ├─ Low confidence / sensitive intent ──► HITL Escalation Ticket
      │
      └─ Normal intent ──► Vector Retrieval (ChromaDB or TF-IDF)
                                  │
                                  ▼
                           LangGraph Workflow
                                  │
                                  ▼
                          Grounded LLM Answer
                        (with source previews)
```

The LangGraph workflow handles state, conditional branching, and routing logic. The retrieval backend is swappable: use ChromaDB with OpenAI embeddings in production, or the built-in TF-IDF fallback for local development without any API quota.

---

## Features

**Ingestion pipeline**
- Upload any customer support PDF through the web UI or CLI
- Automatic text extraction, chunking (with configurable overlap), and embedding
- Metadata preserved per chunk for source attribution

**Retrieval layer**
- ChromaDB vector store with OpenAI embeddings (`text-embedding-3-small`) for production
- Local TF-IDF fallback — fully functional without an API key, useful for demos

**Routing and escalation**
- Intent classifier detects query type before retrieval
- Confidence threshold check (default: 0.62) decides whether to answer or escalate
- Sensitive support patterns trigger automatic human-in-the-loop (HITL) ticket creation

**Answer generation**
- Answers grounded strictly in retrieved chunks
- Retrieved source previews returned alongside every answer
- Routing metadata (intent, confidence, escalation flag) exposed in the response

**Interfaces**
- Web UI with PDF upload, ingestion status, chat interface, and source previews
- CLI for scripted ingestion and single-shot queries

---

## Quick Start

### Prerequisites

- Python 3.11+
- OpenAI API key (optional — local mode works without it)

### Setup

```bash
git clone <your-repo-url>
cd RAG-Based-Customer-Support-Assistant

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### Local mode (no API key needed)

```bash
python -m src.rag_support.cli ingest data/knowledge_base.pdf
python -m src.rag_support.cli ask "How do I reset my password?"
```

This uses the TF-IDF retriever. No OpenAI quota is consumed.

### OpenAI mode

Edit `.env`:

```env
RAG_MODE=openai
OPENAI_API_KEY=sk-...
```

Then run the same ingest and ask commands. ChromaDB will be used for retrieval.

### Web UI

```bash
python web/server.py --port 8000
```

Open `http://127.0.0.1:8000` — upload a PDF, wait for ingestion, then start chatting.

---

## Configuration Reference

All settings live in `.env` and are loaded by `src/rag_support/config.py`.

| Variable | Default | Description |
|---|---|---|
| `RAG_MODE` | `local` | `local` for TF-IDF, `openai` for ChromaDB + OpenAI |
| `OPENAI_API_KEY` | — | Required only for `openai` mode |
| `OPENAI_MODEL` | `gpt-4o-mini` | LLM used for answer generation |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model |
| `CHROMA_DIR` | `./chroma_db` | Where ChromaDB persists indexes |
| `CHUNK_SIZE` | `900` | Characters per chunk |
| `CHUNK_OVERLAP` | `150` | Overlap between adjacent chunks |
| `TOP_K` | `4` | Number of chunks retrieved per query |
| `CONFIDENCE_THRESHOLD` | `0.62` | Below this, the query escalates to HITL |

---

## Project Structure

```
.
├── src/
│   └── rag_support/
│       ├── cli.py              Command-line interface
│       ├── config.py           Settings loader
│       ├── document_loader.py  PDF text extraction
│       ├── chunking.py         Recursive text splitting with overlap
│       ├── embeddings.py       OpenAI embedding setup
│       ├── vector_store.py     ChromaDB retrieval (OpenAI mode)
│       ├── local_store.py      TF-IDF retrieval (local mode)
│       ├── routing.py          Intent classification and escalation logic
│       ├── hitl.py             Human-in-the-loop ticket creation
│       ├── graph.py            LangGraph workflow definition
│       └── rag.py              Answer generation and source attribution
├── web/
│   ├── server.py               Lightweight HTTP server + REST endpoints
│   └── static/                 Browser frontend (HTML/CSS/JS)
├── data/                       Drop your knowledge_base.pdf here
├── docs/                       HLD, LLD, and Technical Documentation
├── scripts/
│   └── build_pdfs.py           Regenerate PDF documentation
├── chroma_db/                  ChromaDB persistence (auto-created)
├── requirements.txt
├── .env.example
└── README.md
```

---

## CLI Reference

```bash
# Ingest a PDF into the retrieval index
python -m src.rag_support.cli ingest data/knowledge_base.pdf

# Ask a single question
python -m src.rag_support.cli ask "What is the refund policy?"

# Ask in OpenAI mode explicitly
RAG_MODE=openai python -m src.rag_support.cli ask "How do I upgrade my plan?"
```

---

## How Routing Works

Every query goes through three checks before an answer is generated:

1. **Intent classification** — determines the query type (account, billing, technical, general, sensitive)
2. **Confidence check** — if retrieval similarity falls below `CONFIDENCE_THRESHOLD`, escalation is triggered regardless of intent
3. **Sensitivity check** — certain intent classes (legal, abuse, data deletion) always escalate

When escalation is triggered, the system returns an escalation ticket with the original query and routing reason instead of a synthesized answer.

---

## Dependencies

```
langgraph          LangGraph workflow orchestration
langchain          LLM chaining and document abstractions
langchain-chroma   ChromaDB integration
langchain-openai   OpenAI LLM + embedding wrappers
chromadb           Vector database
pypdf              PDF text extraction
scikit-learn       TF-IDF vectorizer for local mode
python-dotenv      Environment variable loading
uvicorn            ASGI server
```

---

## Extending the System

- **Swap the LLM** — replace `gpt-4o-mini` with any LangChain-compatible model
- **Add re-ranking** — insert a cross-encoder re-ranker between retrieval and generation
- **Persistent ticket DB** — connect `hitl.py` to a real ticketing system (Jira, Zendesk)
- **Multi-PDF support** — extend the ingestion pipeline to index multiple knowledge bases under separate ChromaDB collections
- **Evaluation** — plug in RAGAS to measure context precision, faithfulness, and answer relevance against a ground-truth QA set

```bash
python scripts/build_pdfs.py
```
