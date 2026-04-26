# Technical Documentation: RAG-Based Customer Support Assistant

## 1. Introduction

This project implements a Retrieval-Augmented Generation customer support assistant with workflow orchestration and human-in-the-loop escalation. The assistant ingests a PDF knowledge base, retrieves relevant document chunks, answers user questions from retrieved context, and escalates uncertain or sensitive cases to a human agent.

The goal is to demonstrate a realistic AI system design: not only text generation, but also retrieval, stateful workflow control, route decisions, confidence checks, and fallback behavior.

## 2. What is RAG

Retrieval-Augmented Generation is a pattern where an application retrieves external knowledge before generating an answer. The retrieved knowledge becomes the context for the model.

Traditional LLM-only chat:

```text
User question -> LLM -> Answer
```

RAG-based support assistant:

```text
User question -> Retriever -> Relevant PDF chunks -> LLM -> Grounded answer
```

RAG is useful because it:

- Reduces hallucination.
- Uses current company-specific documents.
- Provides source traceability.
- Allows the knowledge base to be updated without retraining the model.
- Supports domain-specific answers for customer support.

## 3. Use Case Overview

The assistant is designed for customer support teams that maintain policies, FAQs, manuals, or troubleshooting guides as PDFs. A customer can ask questions such as:

- "How do I reset my password?"
- "How do I fix a paper jam?"
- "Why was I charged twice?"
- "I want to talk to a human agent."

The system answers only when the retrieved context is strong enough. Otherwise, it creates a HITL escalation ticket.

## 4. System Architecture

The architecture has two major flows: ingestion and query answering.

### Ingestion Architecture

```text
PDF Upload
   |
   v
Document Loader
   |
   v
Chunking Module
   |
   v
Embedding Model
   |
   v
ChromaDB Vector Store
```

### Query Architecture

```text
Customer Query
   |
   v
LangGraph Process Node
   |
   +--> Intent Detection
   +--> Retrieval from Vector Store
   +--> Confidence Check
   +--> Route Decision
   |
   v
LangGraph Output Node
   |
   +--> Grounded Answer
   +--> HITL Escalation
```

## 5. Component Interactions

### Document Loader and Chunker

The loader extracts PDF text and keeps page metadata. The chunker converts page text into smaller overlapping sections. This creates retrieval units that are small enough for precision but large enough to preserve support context.

### Embeddings and Vector Store

Each chunk is embedded and stored in ChromaDB with metadata. At query time, the query is embedded and compared against chunk vectors. The vector store returns the most relevant chunks with scores.

### Retriever and Router

The retriever provides candidate context. The router uses retrieval scores and intent signals to decide if the assistant should answer automatically.

### LangGraph Workflow

LangGraph coordinates the flow. The graph state carries query, retrieved documents, scores, route decision, final answer, and optional ticket.

### LLM and HITL

The output node chooses between generating an answer or creating a HITL ticket. This ensures the system has a responsible fallback for uncertainty.

## 6. Design Decisions

### Chunk Size and Overlap

The default chunk size is 900 characters with 150 characters of overlap. This was selected because support instructions often contain short procedural steps. A 900-character chunk usually captures a complete answer section, while overlap helps when the relevant answer spans a boundary.

Trade-off:

- Smaller chunks improve precision but can lose context.
- Larger chunks preserve context but can dilute retrieval.
- Overlap increases index size but improves continuity.

### Embedding Strategy

OpenAI `text-embedding-3-small` is used in the designed ChromaDB path. It is cost-effective and suitable for semantic search over support documents. Query and chunk embeddings share the same model to keep vector comparisons consistent.

The project also includes a local TF-IDF fallback. This keeps the working project usable without API quota, but it is not the main production embedding strategy.

### Retrieval Strategy

The retriever returns top-k chunks, defaulting to four. This provides enough context for most support answers while keeping prompt size and latency controlled.

Potential production enhancement:

- Retrieve top 10 chunks.
- Apply a reranker.
- Send only the best 3 to 5 chunks to the LLM.

### Prompt Design

The prompt tells the LLM:

- It is a customer support assistant.
- It must answer only from the provided context.
- It should avoid unsupported claims.
- It should recommend escalation when context is insufficient.

This prompt design aligns the model with support reliability rather than open-ended conversation.

### Routing Strategy

Routing uses a combination of:

- Intent detection.
- Retrieval confidence.
- Sensitive keyword detection.
- Query complexity.

This hybrid approach is simple, explainable, and appropriate for a first implementation.

## 7. Workflow Explanation

### Why LangGraph

LangGraph is used because the assistant needs structured control flow. A simple chain can retrieve and answer, but it does not clearly represent decision-making. LangGraph makes the system state and node responsibilities explicit.

### State Object

```python
class SupportState(TypedDict, total=False):
    query: str
    retrieved_docs: list[Document]
    scores: list[float]
    route: RouteDecision
    answer: str
    ticket: EscalationTicket
```

### Node 1: Processing Node

Responsibilities:

- Receive query.
- Retrieve relevant chunks.
- Extract scores.
- Detect intent.
- Create route decision.

### Node 2: Output Node

Responsibilities:

- Read route decision.
- Generate grounded answer if safe.
- Create HITL ticket if escalation is needed.

### State Transition

```text
Input:
  {"query": "How do I fix a paper jam?"}

After Process:
  {
    "query": "...",
    "retrieved_docs": [...],
    "scores": [0.30, 0.18, 0.11],
    "route": {
      "intent": "general_support",
      "should_escalate": false,
      "reason": "Sufficient context found for automated answer."
    }
  }

After Output:
  {
    "answer": "Based on the knowledge base...",
    "ticket": null
  }
```

## 8. Conditional Logic

### Intent Detection

The first version uses keyword-based intent detection:

- Account: password, login, profile.
- Billing: invoice, charge, refund, payment.
- Technical: error, failed, bug, not working.
- Complaint: angry, unhappy, complaint.
- Human request: human, agent, representative, manager.
- General support: default.

### Escalation Rules

Escalation is triggered when:

- User asks for a human.
- The issue is sensitive, such as refund, legal, complaint, or cancellation.
- Retrieval confidence is below threshold.
- No relevant context is found.
- The query is complex or multi-part.
- Runtime failure prevents reliable answering.

### Why Escalation Matters

Customer support automation should not answer every question at all costs. A responsible system must know when it is uncertain. HITL protects user experience and reduces operational risk.

## 9. HITL Implementation

The HITL module creates an escalation ticket. In the current implementation, the ticket is in memory and returned in the response. In production, it should be persisted in a ticketing system.

Ticket fields:

- `ticket_id`
- `query`
- `reason`
- `context_preview`
- `created_at`
- `status`

Example:

```json
{
  "ticket_id": "HITL-C80D3DF7",
  "query": "I want a refund and need a manager.",
  "reason": "User requested or implied human support.",
  "status": "open"
}
```

## 10. Working Project

The project includes:

- CLI ingestion and query commands.
- Web UI with PDF upload.
- Local no-quota retrieval mode.
- OpenAI + ChromaDB mode for real embedding-based RAG.
- LangGraph workflow.
- HITL escalation.
- Source previews and confidence display.

### CLI Commands

```bash
python -m src.rag_support.cli ingest data/knowledge_base.pdf
python -m src.rag_support.cli ask "How do I fix a paper jam?"
```

### Web UI Command

```bash
python web/server.py --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

## 11. Testing Strategy

### Functional Tests

- Upload PDF.
- Ingest PDF.
- Ask a known question.
- Confirm answer references the document.
- Ask unrelated question.
- Confirm escalation.
- Ask human request.
- Confirm HITL ticket.

### Unit Test Targets

- `load_pdf`
- `chunk_documents`
- `retrieve`
- `detect_intent`
- `decide_route`
- `create_ticket`
- `answer_query`

### Sample Test Queries

| Query | Expected Behavior |
|---|---|
| How do I fix a paper jam? | Retrieve troubleshooting chunk and answer |
| How do I pair the printer? | Retrieve setup instructions and answer |
| I want to talk to a human agent | Escalate |
| Can I get a refund? | Escalate due to sensitive billing/refund intent |
| What is the capital of France? | Escalate due to missing context |

## 12. Challenges and Trade-offs

### Retrieval Accuracy vs Speed

More retrieved chunks improve recall but increase prompt length. The current top-k value balances accuracy and latency.

### Cost vs Quality

Smaller models reduce cost. Larger models may produce better answers for complex policy interpretation. Environment variables allow model upgrades.

### Local Demo vs Production RAG

Local TF-IDF mode is useful for demos, but production should use embeddings and ChromaDB or a managed vector database.

### Automation vs Human Review

Answering automatically is faster, but escalation is safer for sensitive cases. The routing layer balances speed and risk.

## 13. Observability and Evaluation

Important metrics:

- Retrieval hit rate.
- Average confidence score.
- Escalation rate.
- Answer latency.
- Ingestion time.
- User satisfaction.
- Human override rate.

Logs should include:

- Query ID.
- Intent.
- Top retrieval score.
- Route decision.
- Escalation reason.
- Runtime errors.

## 14. Future Enhancements

### Multi-Document Support

Support multiple PDFs with document IDs, categories, versions, and filtering.

### Feedback Loop

Capture thumbs-up/down ratings and human corrections. Use this data to improve chunking, retrieval, and documentation.

### Memory Integration

Add conversation memory so users can ask follow-up questions.

### Reranking

Use a reranker after vector retrieval to improve top-context quality.

### Production Deployment

Convert the server to FastAPI, add authentication, use a persistent ticket database, and deploy with containerization.

### CRM Integration

Connect HITL tickets to Zendesk, Freshdesk, Jira Service Management, or another support platform.

## 15. Conclusion

The project demonstrates a complete RAG-based customer support AI system. It includes document ingestion, retrieval, answer generation, workflow orchestration, conditional routing, and human escalation. The design is modular, explainable, scalable, and aligned with responsible AI support automation.

