# AI Corporate Docs Agent

RAG-based Q&A system for corporate regulations. The agent answers questions about internal corporate documents, provides citations, asks clarifying questions, escalates to support, or declines out-of-scope requests.

## Quick Links for AI Agent

| Document | Purpose |
|----------|---------|
| [project_context.md](project_context.md) | Tech stack, architecture, goals |
| [semantic_graph.xml](semantic_graph.xml) | Modules and their relationships |
| [dev_plan.xml](dev_plan.xml) | Development phases and tasks |
| [rules/coding_standards.xml](rules/coding_standards.xml) | Python/TypeScript coding rules |
| [rules/security_rules.xml](rules/security_rules.xml) | Security requirements |
| [rules/testing_rules.xml](rules/testing_rules.xml) | Testing strategy |
| [rules/anchor_standards.xml](rules/anchor_standards.xml) | Non-negotiable principles |
| [ANCHORS.md](ANCHORS.md) | Anchor notation system for source files |

## Project Overview

**Goal**: Build an AI agent that:
1. Answers questions about corporate regulations with citations
2. Asks clarifying questions when queries are ambiguous
3. Escalates unanswerable questions to support/experts
4. Declines out-of-scope questions
5. Updates knowledge base when experts provide answers

**Domain**: Corporate governance, Information Security, Project management

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.11+ / FastAPI |
| Database | PostgreSQL |
| Vector Store | Qdrant (hybrid search) |
| Document Processing | Docling |
| LLM | Custom endpoint |
| Embeddings | bge-m3 (dense + sparse) |
| Frontend | React 18 + TypeScript + Vite |

## Architecture

```
User Query → HyDE (query rewriting) → Hybrid Search (dense + sparse)
→ Reranking → LLM Generation → Response with Citations
```

### Agent Response Modes

| Mode | Condition | Response |
|------|-----------|----------|
| Direct Answer | Found relevant docs | Answer + Source + Quote |
| Clarification | Ambiguous query | Up to 3 clarifying questions |
| Escalation | Not in knowledge base | Create support ticket |
| Decline | Out of corporate domain | Polite decline |

## Directory Structure

```
ai-agent-corp-docs_v2/
├── project_context.md          # This file - overview
├── semantic_graph.xml          # Module architecture
├── dev_plan.xml                # Development plan
├── rules/
│   ├── coding_standards.xml    # Coding rules
│   ├── security_rules.xml      # Security requirements
│   ├── testing_rules.xml       # Testing guidelines
│   └── anchor_standards.xml    # Core principles
├── prompts/
│   └── base_regulations_prompt.md  # Agent prompt template
├── docs/                       # Sample corporate documents
│   ├── Проектная деятельность Дирекции ИБ.docx
│   ├── Проектная деятельность ДБРЦТ.docx
│   ├── Пресейловая деятельность Дирекции ИБ.docx
│   └── Организация проектной деятельности Тех дирекции.docx
├── backend/                    # FastAPI application
│   └── app/
│       ├── api/v1/endpoints/   # REST endpoints
│       ├── core/               # Config, database, security
│       ├── integrations/       # LLM, Embedding, Qdrant, Docling clients
│       ├── models/             # SQLAlchemy models
│       ├── schemas/            # Pydantic schemas
│       ├── services/           # Business logic (agent, document, rag)
│       ├── utils/              # Exceptions, logging, validators
│       ├── main.py
│       └── scripts/            # upload_docs.py, upload_single.py
├── frontend/                   # React application
│   └── src/
│       ├── api/                # API client
│       ├── components/         # React components
│       ├── hooks/              # React hooks
│       ├── pages/              # Page components
│       └── types/              # TypeScript types
└── tests/                      # Test suite
    ├── unit/                   # Unit tests
    ├── integration/             # Integration tests
    └── e2e/                    # End-to-end tests
```

## Environment Variables

See `backend/.env.example`:

```env
# LLM
LLM_BASE_URL=http://host:port/api/v1
LLM_API_KEY=
LLM_MODEL=d-agent
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=500

# Embeddings
EMBEDDINGS_BASE_URL=http://host:port/api/v1
EMBEDDINGS_API_KEY=
EMBEDDINGS_DENSE_MODEL=bge-m3-dense
EMBEDDINGS_SPARSE_MODEL=bge-m3-sparse

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
QDRANT_COLLECTION=corporate_docs

# Docling
DOCLING_BASE_URL=http://host:port
DOCLING_TIMEOUT=300

# Database
DATABASE_URL=postgresql://user:pass@host:5432/corporate_docs

# RAG
CHUNK_SIZE=512
CHUNK_OVERLAP=128
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/messages` | Send message, get response |
| GET | `/api/v1/conversations/{id}/messages` | Get conversation history |
| GET | `/api/v1/conversations` | List conversations |
| POST | `/api/v1/documents/upload` | Upload document |
| GET | `/api/v1/documents` | List documents |
| DELETE | `/api/v1/documents/{id}` | Remove document |
| GET | `/api/v1/escalations` | List escalations (admin) |
| POST | `/api/v1/escalations/{id}/answer` | Submit expert answer |
| GET | `/api/v1/health` | Health check |

## Key Principles (from anchor_standards.xml)

1. **Answer Quality First** — Never hallucinate. Always cite sources.
2. **Security is Non-Negotiable** — Mask PII, no secrets in code.
3. **Transparency** — Be honest about what you don't know.
4. **RAG is Core** — Every query goes through retrieval.
5. **Four Response Modes** — Answer, Clarify, Escalate, Decline.
6. **Answer Template is Mandatory** — Always follow `Ответ / Источник / Цитата / Вопросы` format.
7. **REST for Chat** — No WebSockets.
8. **Escalations Update KB** — Every expert answer enriches the knowledge base.

## Development Phases

See [dev_plan.xml](dev_plan.xml) for detailed phases. **All phases completed.**

| Phase | Name | Status |
|-------|------|--------|
| 1 | Foundation | Completed |
| 2 | Document Processing | Completed |
| 3 | RAG Pipeline | Completed |
| 4 | Agent Logic | Completed |
| 5 | Chat API | Completed |
| 6 | Frontend | Completed |
| 7 | Testing | Completed |
| 8 | Polish | Completed |

## Sample Corporate Roles

From training documents:

- **РП** (Руководитель проекта) — Project Manager
- **АМ** (Аккаунт-менеджер) — Account Manager
- **SS** (Менеджер по продаже решений) — Solution Sales
- **ПА** (Пресейл-архитектор) — Pre-Sale Architect
- **TPS** (Технический пресейл-специалист) — Technical Pre-Sale Specialist
- **ГИП** (Главный инженер проекта) — Chief Project Engineer
- **Дирекция ИБ** — Information Security Directorate

## Getting Started

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Start backend
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Document Upload

Documents can be uploaded in three ways:

| Method | Command | Description |
|--------|---------|-------------|
| Batch (CLI) | `cd backend && python -m scripts.upload_docs` | Uploads all `.docx`/`.pdf` from `docs/` folder |
| Single (CLI) | `cd backend && python -m scripts.upload_single <path>` | Uploads one specific file |
| Web Interface | POST `/api/v1/documents/upload` | Upload via REST API (multipart/form-data) |

**Examples:**

```bash
# Batch upload all documents from docs/
cd backend
python -m scripts.upload_docs

# Single file upload
python -m scripts.upload_single ../docs/Пресейловая деятельность Дирекции ИБ.docx
```

Supported formats: `.docx`, `.pdf`

## Testing

```bash
# Backend tests
pytest --cov=app tests/

# Frontend tests
cd frontend
npm test
```

## Documentation for AI Agents

When working on this codebase:

1. Read [project_context.md](project_context.md) first to understand the tech stack
2. Consult [semantic_graph.xml](semantic_graph.xml) for module relationships
3. Check [anchor_standards.xml](rules/anchor_standards.xml) for non-negotiable rules
4. Follow [ANCHORS.md](ANCHORS.md) for source code documentation format
5. Follow [coding_standards.xml](rules/coding_standards.xml) for code style
6. Review [security_rules.xml](rules/security_rules.xml) before handling data
7. See [testing_rules.xml](rules/testing_rules.xml) for testing requirements
8. Refer to [dev_plan.xml](dev_plan.xml) for implementation phases

---

**Note**: This project uses the agent prompt template from `prompts/base_regulations_prompt.md` which defines the exact response format and behavior rules.