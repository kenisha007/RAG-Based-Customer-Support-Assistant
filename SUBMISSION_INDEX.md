# Submission Index

## Required PDF Deliverables

- `outputs/HLD_RAG_Customer_Support_Assistant.pdf`
- `outputs/LLD_RAG_Customer_Support_Assistant.pdf`
- `outputs/Technical_Documentation_RAG_Customer_Support_Assistant.pdf`

## Editable Document Sources

- `docs/HLD_RAG_Customer_Support_Assistant.md`
- `docs/LLD_RAG_Customer_Support_Assistant.md`
- `docs/Technical_Documentation_RAG_Customer_Support_Assistant.md`

## Working Project

- `src/rag_support/` contains the RAG assistant implementation.
- `README.md` contains setup and run instructions.
- `.env.example` contains required environment variables.
- `requirements.txt` contains Python dependencies.

## Commands

```bash
python scripts/build_pdfs.py
python -m src.rag_support.cli ingest data/knowledge_base.pdf
python -m src.rag_support.cli ask "How do I reset my password?"
```

Default run mode is local TF-IDF retrieval, which works without OpenAI quota. Set `RAG_MODE=openai` in `.env` only when you have API credits available.
