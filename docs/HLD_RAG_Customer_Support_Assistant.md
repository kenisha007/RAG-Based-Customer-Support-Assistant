# High-Level Design: RAG-Based Customer Support Assistant

## 1. Executive Summary

This system is a customer support assistant that answers user questions from an uploaded PDF knowledge base. It uses Retrieval-Augmented Generation (RAG) so answers are grounded in company documentation instead of model memory. The assistant also contains a decision-making layer: it classifies query intent, checks retrieval confidence, detects sensitive support situations, and escalates uncertain cases to a human support agent.

The design intentionally goes beyond a simple chatbot. It separates ingestion, retrieval, workflow orchestration, answer generation, routing, and human-in-the-loop escalation into independent layers. This makes the system easier to scale, test, replace, and extend.

## 2. Problem Definition

Customer support teams need fast and accurate answers for repetitive questions such as setup instructions, troubleshooting, account issues, billing policy, and product usage. A generic chatbot may hallucinate, answer from outdated model knowledge, or fail to recognize when a human should take over.

The problem is to design a system that:

- Uses a PDF support knowledge base as the source of truth.
- Retrieves only relevant document sections for each question.
- Produces grounded, contextual answers.
- Makes routing decisions based on intent and confidence.
- Escalates high-risk or low-confidence cases to a human.
- Can be evolved into a production support assistant.

## 3. System Scope

### In Scope

- PDF upload and ingestion.
- PDF text extraction with metadata.
- Text chunking with overlap.
- Embedding generation.
- Vector storage in ChromaDB.
- Query-time retrieval from document chunks.
- LangGraph workflow orchestration.
- Two-node logical flow: Input -> Process -> Output.
- Conditional routing based on intent, confidence, and escalation triggers.
- Customer support bot interface through CLI and web UI.
- HITL escalation ticket creation.
- Local fallback mode for demonstration without paid API quota.

### Out of Scope for Version 1

- Full CRM integration.
- Authentication and multi-tenant access control.
- Persistent production ticket database.
- Voice support.
- Multi-language support.
- Real-time agent chat handoff.
- Enterprise deployment automation.

## 4. Users and Actors

- Customer: asks support questions through the chat interface.
- Support Assistant: retrieves context, generates answers, and decides whether to escalate.
- Human Support Agent: reviews escalated cases when automation is not confident enough.
- Admin / Support Engineer: uploads PDFs, rebuilds indexes, monitors system quality, and updates the knowledge base.

## 5. High-Level Architecture

### Architecture Diagram

```mermaid
flowchart LR
    U[Customer Web UI / CLI] --> API[Application API]
    API --> G[LangGraph Workflow]

    PDF[PDF Knowledge Base] --> L[Document Loader]
    L --> C[Chunking Module]
    C --> E[Embedding Model]
    E --> V[(ChromaDB Vector Database)]

    G --> P[Process Node]
    P --> Q[Query Embedding]
    Q --> R[Retriever]
    R --> V
    R --> D[Routing Decision Layer]
    D --> O[Output Node]
    O --> A[Grounded LLM Answer]
    O --> H[HITL Escalation Ticket]
    H --> S[Human Support Agent]
```

### PDF-Friendly Diagram

```text
Customer UI / CLI
      |
      v
Application API
      |
      v
LangGraph Workflow
      |
      +--> Process Node
      |       |
      |       +--> Intent Detection
      |       +--> Query Embedding
      |       +--> Vector Retrieval from ChromaDB
      |       +--> Confidence Calculation
      |       +--> Route Decision
      |
      +--> Output Node
              |
              +--> LLM Answer from Retrieved Context
              |
              +--> HITL Escalation Ticket

Ingestion Pipeline:
PDF -> Loader -> Chunker -> Embedding Model -> ChromaDB
```

## 6. Component Overview

### User Interface Layer

The project provides both CLI and web UI access. The web UI supports PDF upload, ingestion, chat interaction, confidence display, retrieved source preview, and route visibility. This makes the system demonstrable and usable by non-technical reviewers.

### Application API Layer

The API receives upload and query requests from the UI. It calls the ingestion pipeline for PDFs and invokes the LangGraph workflow for support questions. The API boundary keeps frontend interaction separate from RAG logic.

### Document Loader

The loader extracts text from the PDF page by page. Each extracted page is represented as a document object with metadata such as source file and page number. This metadata is critical for explainability because the final answer can show where the information came from.

### Chunking Module

The chunking module splits extracted text into overlapping chunks. Overlap preserves context across chunk boundaries, which is important when a support answer spans multiple sentences or steps.

### Embedding System

The embedding system converts each text chunk into a numerical vector that captures semantic meaning. Query text is embedded the same way so it can be compared against stored chunks.

### Vector Database

ChromaDB stores embeddings, chunk text, and metadata. At query time, it performs similarity search and returns the most relevant chunks. The project also includes a local TF-IDF fallback for demos when API quota is unavailable, but ChromaDB remains the designed vector database path.

### Retrieval Layer

The retrieval layer requests the top-k relevant chunks and relevance scores. These scores support both answer generation and route decisions.

### LLM Processing Layer

The LLM receives the retrieved context and user query. The prompt instructs the model to answer only from the knowledge base and avoid unsupported claims. This reduces hallucination risk.

### LangGraph Workflow Engine

LangGraph orchestrates the control flow. The workflow is intentionally explicit: one node processes the input and decides routing, and the second node produces the output.

### Routing Layer

The routing layer detects intent and evaluates confidence. It decides whether the system should answer automatically or escalate to a human.

### HITL Module

The HITL module creates an escalation ticket with query, reason, timestamp, and context preview. This ensures uncertain cases are handled responsibly.

## 7. End-to-End Data Flow

### Ingestion Flow

1. Admin uploads a PDF knowledge base.
2. The system validates the PDF.
3. The document loader extracts page-level text.
4. The chunker splits text into overlapping chunks.
5. The embedding model creates vectors for each chunk.
6. Chunks, metadata, and vectors are stored in ChromaDB.
7. The system marks the knowledge base as ready for retrieval.

### Query Flow

1. Customer submits a support question.
2. LangGraph receives the query as workflow input.
3. The process node detects intent.
4. The process node retrieves relevant chunks.
5. The process node calculates confidence and route decision.
6. The output node either generates an answer or creates a HITL ticket.
7. The UI displays the answer, confidence, route, and retrieved sources.

## 8. Technology Choices

### ChromaDB

ChromaDB was selected because it is lightweight, persistent, developer-friendly, and suitable for local project demonstration. It supports the core production concept of vector similarity search while avoiding infrastructure complexity.

### LangGraph

LangGraph was selected because the assistant needs workflow control and decision-making. A normal sequential chain can answer questions, but LangGraph makes state, nodes, and routing decisions explicit.

### OpenAI Embeddings and LLM

The design uses `text-embedding-3-small` for embeddings and `gpt-4o-mini` for answer generation because they balance cost, latency, and quality. The system can be upgraded to stronger models if the support domain becomes more sensitive.

### Local Demo Mode

The project includes a local retrieval mode using TF-IDF so the working project remains demonstrable even without paid API quota. This does not replace the ChromaDB design; it is a practical fallback for evaluation and development.

### Python Backend

Python was selected because the LangChain, LangGraph, ChromaDB, and PDF-processing ecosystem is mature and efficient for RAG development.

## 9. Quality Attributes

### Accuracy

Accuracy is improved by grounding answers in retrieved chunks and showing source previews. The system avoids answering when context confidence is too low.

### Reliability

The workflow has clear failure paths. Missing PDFs, empty retrieval results, low confidence, and sensitive intents are routed to safe responses or HITL escalation.

### Scalability

The ingestion pipeline, vector store, retrieval service, and UI can be separated into independent services. For larger loads, ChromaDB can be replaced with a managed vector database.

### Explainability

Every answer includes route metadata, confidence, and source context. This helps users and reviewers understand why the system responded or escalated.

### Maintainability

Modules are separated by responsibility: loader, chunker, embeddings, vector store, retriever, routing, HITL, graph, CLI, and web UI.

## 10. Scalability Considerations

### Large Documents

Large PDFs should be processed in batches. Metadata should include document ID, version, section, page, chunk ID, and ingestion timestamp. Incremental ingestion can re-index only changed documents.

### High Query Volume

The application API can be scaled horizontally. Retrieval can be cached for frequent questions. LLM responses can be streamed and rate-limited.

### Vector Store Growth

For a small support assistant, local ChromaDB is sufficient. For production, a managed vector store can provide replication, backups, monitoring, and higher concurrency.

### Latency

Latency can be reduced by limiting top-k retrieval, caching embeddings for repeated queries, using smaller models for simple intents, and escalating instead of calling the LLM when retrieval confidence is poor.

## 11. Security and Governance

- Validate uploaded PDFs before ingestion.
- Restrict supported file types to PDF.
- Do not expose API keys to the frontend.
- Log escalation reasons without storing unnecessary sensitive data.
- Version knowledge base documents so answers can be traced to the document version.
- Add access control before production deployment.

## 12. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Poor PDF extraction | Missing or incorrect answers | Keep page metadata, test PDFs, allow document cleanup |
| Hallucinated answer | User receives wrong support guidance | Ground prompt in retrieved context and escalate low confidence |
| Low retrieval quality | Relevant answer not found | Tune chunk size, overlap, top-k, and metadata |
| API quota failure | Project cannot run | Local fallback mode for demo |
| Sensitive customer issue | Automation may mishandle case | HITL escalation for complaint, refund, legal, and human-request intents |

## 13. Success Metrics

- Retrieval hit rate for known support questions.
- Percentage of answerable queries resolved automatically.
- Escalation precision for sensitive or low-confidence cases.
- Average response latency.
- Human review acceptance rate.
- User satisfaction rating after response.

