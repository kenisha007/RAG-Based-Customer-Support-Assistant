# Low-Level Design: RAG-Based Customer Support Assistant

## 1. Purpose

This document describes how the RAG-based customer support assistant is implemented internally. It defines module responsibilities, data structures, workflow state, routing logic, interfaces, error handling, and test strategy.

## 2. Module-Level Design

### Configuration Module

File: `src/rag_support/config.py`

Responsibilities:

- Load environment variables from `.env`.
- Store model names, ChromaDB path, collection name, chunk settings, retrieval top-k, and confidence thresholds.
- Control run mode through `RAG_MODE`.

Key settings:

```text
RAG_MODE=local or openai
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
CHROMA_DIR=./chroma_db
COLLECTION_NAME=customer_support_kb
CHUNK_SIZE=900
CHUNK_OVERLAP=150
TOP_K=4
CONFIDENCE_THRESHOLD=0.62
```

### Document Processing Module

File: `src/rag_support/document_loader.py`

Responsibilities:

- Accept a PDF file path.
- Validate file existence.
- Extract PDF text through `PyPDFLoader`.
- Preserve page-level metadata.
- Return a list of LangChain `Document` objects.

Input:

```python
load_pdf("data/knowledge_base.pdf")
```

Output:

```python
list[Document]
```

### Chunking Module

File: `src/rag_support/chunking.py`

Responsibilities:

- Split page text into chunks using `RecursiveCharacterTextSplitter`.
- Use configured chunk size and overlap.
- Preserve metadata from the source document.
- Add `chunk_id` to every chunk.

Design reason:

Chunk overlap prevents loss of context when support instructions cross chunk boundaries. This is important for procedural answers such as troubleshooting steps.

### Embedding Module

File: `src/rag_support/embeddings.py`

Responsibilities:

- Create the OpenAI embedding model.
- Validate `OPENAI_API_KEY`.
- Return a reusable embedding function for ChromaDB.

Failure mode:

If the API key is missing or quota is unavailable, OpenAI mode fails clearly. The application can run in local mode for demonstration.

### Vector Storage Module

File: `src/rag_support/vector_store.py`

Responsibilities:

- Select the retrieval backend based on `RAG_MODE`.
- In OpenAI mode, persist chunk embeddings in ChromaDB.
- In local mode, call the local TF-IDF index.
- Return retrieved documents and scores.

OpenAI path:

```text
chunks -> OpenAIEmbeddings -> ChromaDB -> similarity_search_with_relevance_scores()
```

Local demo path:

```text
chunks -> TF-IDF matrix -> local_index.pkl -> cosine_similarity()
```

### Local Store Module

File: `src/rag_support/local_store.py`

Responsibilities:

- Build a local TF-IDF index.
- Persist chunks, vectorizer, and sparse matrix.
- Retrieve top-k matching chunks without external API calls.

Purpose:

This module exists to keep the working project runnable when OpenAI quota is unavailable. It is not the main production vector database design.

### Retrieval Module

Function: `retrieve(query: str, k: int | None)`

Responsibilities:

- Embed or vectorize the query.
- Retrieve top-k relevant chunks.
- Return `(Document, score)` pairs.
- Provide scores to the routing layer.

### RAG Answer Module

File: `src/rag_support/rag.py`

Responsibilities:

- Format retrieved context with source and page metadata.
- Build a grounded support prompt.
- Generate an answer in OpenAI mode.
- Produce an extractive answer in local demo mode.

Prompt rules:

- Answer only from retrieved context.
- Be concise and support-oriented.
- Recommend escalation if context is insufficient.

### Routing Module

File: `src/rag_support/routing.py`

Responsibilities:

- Detect customer support intent.
- Calculate best retrieval confidence.
- Apply escalation rules.
- Return a structured `RouteDecision`.

Supported intents:

```python
general_support
account
billing
technical
complaint
human_request
```

### HITL Module

File: `src/rag_support/hitl.py`

Responsibilities:

- Create an escalation ticket.
- Generate ticket ID.
- Store query, reason, context preview, timestamp, and status.

Ticket output:

```python
EscalationTicket(
    ticket_id="HITL-1234ABCD",
    query="...",
    reason="Retrieved context confidence is below threshold.",
    context_preview="...",
    created_at="...",
    status="open"
)
```

### Graph Execution Module

File: `src/rag_support/graph.py`

Responsibilities:

- Define the `SupportState`.
- Implement `process_node`.
- Implement `output_node`.
- Compile the LangGraph workflow.
- Invoke the workflow for a query.

### CLI Module

File: `src/rag_support/cli.py`

Responsibilities:

- Provide `ingest` command.
- Provide `ask` command.
- Print JSON output for evaluation.

### Web UI Module

Files:

- `web/server.py`
- `web/static/index.html`
- `web/static/styles.css`
- `web/static/app.js`

Responsibilities:

- Serve frontend assets.
- Upload PDFs.
- Trigger ingestion.
- Ask support questions.
- Display route, confidence, and source previews.

## 3. Core Data Structures

### Document Representation

```python
Document(
    page_content="Extracted PDF page text",
    metadata={
        "source": "data/knowledge_base.pdf",
        "page": 14
    }
)
```

### Chunk Representation

```python
Document(
    page_content="Chunked support text",
    metadata={
        "source": "data/knowledge_base.pdf",
        "page": 14,
        "chunk_id": 37
    }
)
```

### Embedding Record

```json
{
  "id": "chunk-37",
  "text": "How do I clear a paper jam?...",
  "vector": [0.012, -0.044, 0.091],
  "metadata": {
    "source": "data/knowledge_base.pdf",
    "page": 14,
    "chunk_id": 37
  }
}
```

### Route Decision

```python
RouteDecision(
    intent=Intent.TECHNICAL,
    should_escalate=False,
    reason="Sufficient context found for automated answer.",
    confidence=0.78
)
```

### Graph State

```python
class SupportState(TypedDict, total=False):
    query: str
    retrieved_docs: list[Document]
    scores: list[float]
    route: RouteDecision
    answer: str
    ticket: EscalationTicket
```

### API Response Schema

```json
{
  "query": "How do I fix a paper jam?",
  "answer": "Based on the knowledge base...",
  "intent": "technical",
  "confidence": 0.78,
  "escalated": false,
  "reason": "Sufficient context found for automated answer.",
  "sources": [
    {
      "source": "data/knowledge_base.pdf",
      "page": 14,
      "preview": "How do I clear a paper jam?..."
    }
  ]
}
```

## 4. LangGraph Workflow Design

### Required Two-Node Logical Flow

```text
Input -> Process -> Output
```

The implementation maps this to:

```text
query -> process_node -> output_node -> final response
```

### Process Node

Input:

```python
{"query": "..."}
```

Operations:

1. Retrieve top-k chunks.
2. Extract relevance scores.
3. Detect intent.
4. Decide route.
5. Add retrieved documents, scores, and route decision to state.

Output:

```python
{
  "query": "...",
  "retrieved_docs": [...],
  "scores": [...],
  "route": RouteDecision(...)
}
```

### Output Node

Operations:

1. Read route decision.
2. If escalation is required, create HITL ticket.
3. If escalation is not required, generate answer from retrieved context.
4. Return final state.

Output:

```python
{
  "query": "...",
  "answer": "...",
  "ticket": optional
}
```

## 5. Conditional Routing Logic

### Intent Detection Rules

| Intent | Trigger Examples |
|---|---|
| billing | invoice, payment, refund, charge, billing |
| account | password, login, account, profile |
| technical | error, bug, not working, failed, technical |
| complaint | complaint, angry, unhappy |
| human_request | human, agent, representative, manager |
| general_support | default intent |

### Escalation Conditions

The system escalates when any condition is true:

- User explicitly asks for a human agent.
- Query includes sensitive words such as refund, legal, complaint, manager, cancel, or escalate.
- Best retrieval score is below threshold.
- No relevant chunks are returned.
- Query is unusually long or multi-part.
- Retrieval, LLM, or ingestion fails.

### Confidence Thresholds

OpenAI / ChromaDB mode uses a higher relevance threshold because semantic similarity scores are stronger. Local TF-IDF mode uses a lower threshold because sparse lexical scores are naturally smaller.

```text
openai mode threshold: CONFIDENCE_THRESHOLD
local mode threshold: 0.12
```

### Routing Output

```text
Answer route:
    confidence >= threshold
    no sensitive trigger
    no human request

Escalation route:
    confidence < threshold
    or sensitive trigger
    or human request
    or complex query
```

## 6. HITL Design

### Trigger Points

HITL can be triggered in the process node after retrieval and routing evaluation. It can also be used as a fallback for runtime failures.

### Ticket Contents

- Ticket ID.
- User query.
- Escalation reason.
- Retrieved context preview.
- Creation timestamp.
- Status.

### Human Response Lifecycle

1. Ticket is created.
2. Human reviews query and retrieved context.
3. Human responds to customer.
4. Resolved answer can be reviewed for knowledge base improvement.
5. Approved content can be added to future PDF versions or FAQ entries.

## 7. Interfaces

### CLI Ingestion

```bash
python -m src.rag_support.cli ingest data/knowledge_base.pdf
```

Output:

```text
Ingested 15 pages into 38 chunks.
```

### CLI Query

```bash
python -m src.rag_support.cli ask "How do I fix a paper jam?"
```

Output:

```json
{
  "query": "How do I fix a paper jam?",
  "answer": "Based on the knowledge base...",
  "intent": "general_support",
  "confidence": 0.3,
  "escalated": false,
  "reason": "Sufficient context found for automated answer."
}
```

### Web API

```text
GET /api/status
POST /api/ingest
POST /api/ask
```

## 8. Error Handling

| Error | Handling Strategy |
|---|---|
| PDF file missing | Return clear error and ask user to upload a PDF |
| Empty PDF text | Fail ingestion and request a readable PDF |
| Unsupported file type | Reject upload |
| No relevant chunks | Escalate to HITL |
| Low retrieval confidence | Escalate to HITL |
| OpenAI quota failure | Use local mode for demo or show configuration error |
| LLM generation failure | Escalate to HITL in production |
| Invalid user query | Return validation error |

## 9. Logging and Observability

Production logging should capture:

- Ingestion start and completion.
- Number of pages and chunks.
- Query text hash or redacted query.
- Intent.
- Retrieval score.
- Escalation decision.
- Latency per stage.
- Runtime errors.

Metrics should include:

- Average retrieval latency.
- Average answer latency.
- Escalation rate.
- No-context rate.
- Top-k retrieval score distribution.
- User feedback score.

## 10. Testing Plan

### Unit Tests

- PDF loader raises error for missing file.
- Chunker preserves metadata and creates chunk IDs.
- Router detects billing, account, technical, complaint, and human request intents.
- Router escalates low-confidence cases.
- HITL ticket contains ID, query, reason, and timestamp.

### Integration Tests

- Ingest known sample PDF.
- Ask an answerable support question.
- Confirm retrieved source includes expected page.
- Ask a human request and verify escalation.
- Ask an unrelated question and verify low-confidence escalation.

### UI Tests

- Upload PDF through browser.
- Click ingest and verify index status changes.
- Submit query and verify answer appears.
- Verify confidence meter and retrieved sources update.

## 11. Performance Considerations

- Chunk size affects retrieval quality and index size.
- Top-k affects latency and context quality.
- Local ChromaDB is acceptable for small datasets.
- Production systems should use async processing for ingestion.
- Large PDFs should be indexed in background jobs.
- Query responses can stream once LLM generation begins.

## 12. Extensibility

The design supports future upgrades:

- Replace keyword intent detection with an LLM classifier.
- Add multi-document collections.
- Persist HITL tickets in a database.
- Add user feedback and answer ratings.
- Use reranking after vector retrieval.
- Add conversation memory for follow-up questions.
- Deploy backend as FastAPI or another production API service.

