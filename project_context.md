# AI Corporate Docs Agent — Project Context

## 1. Project Overview

**Project Name**: AI Corporate Docs Agent (RAG-based)
**Type**: Q&A System for Corporate Regulations

**Goal**: Build an AI agent that answers questions about corporate regulations using RAG (Retrieval-Augmented Generation). The agent searches internal documents, provides citations, asks clarifying questions, escalates to support, or declines out-of-scope requests.

**Domain**: Corporate governance, Information Security (IS), Project management.

---

## 2. Technology Stack

### Backend
- **Framework**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL (queries, conversations, escalations)
- **Vector Store**: Qdrant (hybrid dense+sparse search)
- **LLM**: Custom endpoint (`LLM_BASE_URL`)
- **Embeddings**: Custom endpoint (`EMBEDDINGS_BASE_URL`)
- **Document Processing**: Docling service (`DOCLING_BASE_URL`)
- **Reranking**: LLM-based reranker (`RERANK_LLM_MODEL`)

### Frontend
- **Framework**: React 18+ with TypeScript
- **Build Tool**: Vite
- **State Management**: React Query / Zustand
- **HTTP Client**: Axios

### Infrastructure
- Qdrant (remote, not local)
- Docling (remote, not local)
- PostgreSQL (remote)

---

## 3. Architecture Principles

### 3.1 RAG Pipeline
```
User Query → Query Rewriting (HyDE) → Hybrid Search (dense + sparse) → Reranking → LLM Generation → Response
```

### 3.2 Document Processing
1. Upload DOCX/PDF files
2. Send to Docling service for OCR + parsing
3. Chunk documents: `chunk_size=512, overlap=128`
4. Generate dense embeddings (bge-m3-dense)
5. Generate sparse embeddings (bge-m3-sparse)
6. Store in Qdrant with metadata (document_title, section, last_updated)

### 3.3 Agent Behavior Modes
| Mode | Condition | Response |
|------|-----------|----------|
| Direct Answer | Found relevant docs with citation | Answer + Source + Quote |
| Clarification | Ambiguous query | Up to 3 clarifying questions |
| Escalation | Question outside scope or unanswerable | Create support ticket, notify experts |
| Decline | Clearly out of domain | "Not in scope, contact X department" |

### 3.4 Conversation Flow
1. User sends message
2. System searches docs via RAG
3. If found → generate answer with citation
4. If not found → ask clarifying questions
5. If still not resolved → escalate to support
6. Expert answers → knowledge base is updated

---

## 4. Core Entities

### Roles (from corporate docs)
- **РП** (Руководитель проекта) — Project Manager
- **АМ** (Аккаунт-менеджер) — Account Manager
- **SS** (Менеджер по продаже решений) — Solution Sales
- **ПА** (Пресейл-архитектор) — Pre-Sale Architect
- **TPS** (Технический пресейл-специалист) — Technical Pre-Sale Specialist
- **ГИП** (Главный инженер проекта) — Chief Project Engineer
- **Координатор департамента** — Department Coordinator
- **Дирекция ИБ** — Information Security Directorate

### Key Processes
- Pre-sale activities
- Project initiation
- Project planning
- Contract signing
- Project execution
- Monitoring & reporting
- Risk management
- Project closure

---

## 5. API Endpoints (REST)

### Chat/Message
- `POST /api/v1/messages` — Send message, get response
- `GET /api/v1/conversations/{id}/messages` — Get conversation history
- `GET /api/v1/conversations` — List user conversations

### Documents
- `POST /api/v1/documents/upload` — Upload document for indexing
- `GET /api/v1/documents` — List indexed documents
- `DELETE /api/v1/documents/{id}` — Remove document from index

### Support/Escalation
- `GET /api/v1/escalations` — List open escalations (admin)
- `POST /api/v1/escalations/{id}/answer` — Submit expert answer

### Health
- `GET /api/v1/health` — Service health check

---

## 6. Configuration (Environment Variables)

```env
# LLM Configuration
LLM_BASE_URL=http://host:port/api/v1
LLM_MODEL=d-agent
RERANK_LLM_MODEL=bge-m3-reranker
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=500

# Embeddings
EMBEDDINGS_BASE_URL=http://host:port/api/v1
DENSE_MODEL=bge-m3-dense
SPARSE_MODEL=bge-m3-sparse
EMBEDDING_DIM=1024

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=corporate_docs

# Docling
DOCLING_BASE_URL=http://host:port
DOCLING_TIMEOUT=300

# Database
DATABASE_URL=postgresql://user:pass@host:5432/corporate_docs

# Chunking
CHUNK_SIZE=512
CHUNK_OVERLAP=128

# Server
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
```

---

## 7. Acceptance Criteria

1. Agent answers questions about corporate regulations with citations
2. Agent asks clarifying questions when query is ambiguous
3. Agent escalates unanswerable questions to support
4. Expert answers are added to knowledge base
5. Chat history is persisted in PostgreSQL
6. Documents are indexed in Qdrant with hybrid search
7. API works via REST (no WebSockets)
8. Code is covered by unit tests
9. Security rules are followed (no PII exposure)