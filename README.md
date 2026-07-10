# InsightForge AI

**Transform Documents into Knowledge. Transform Knowledge into Insights.**

AI-powered Research & Knowledge Analysis Platform with document intelligence, RAG chat, discovery, reports, autonomous research workflows, and production-readiness improvements.

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query |
| Backend | FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL + pgvector |
| Auth | JWT (access + refresh cookie) + bcrypt |
| Storage | Local filesystem |

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.11+
- Node.js 20+

## Project Structure

```
InsightForge AI/
├── backend/          # FastAPI API
├── frontend/         # React SPA
├── storage/          # Uploaded documents (gitignored)
├── docker-compose.yml
└── .env.example
```

## Setup

### 1. Start PostgreSQL

```bash
docker compose up -d
```

Wait for the database health check to pass (port `5432`).

### 2. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
Copy `../.env.example` to `.env`
# Edit .env — set JWT_SECRET_KEY to a strong random value

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

Health check: [http://localhost:8000/health](http://localhost:8000/health)

### 3. Frontend

```bash
cd frontend
npm install
Copy `.env.example` to `.env`
npm run dev
```

App: [http://localhost:5173](http://localhost:5173)

## Full Stack Containers

To run the database, backend, and frontend together:

```bash
docker compose up --build
```

- Frontend: [http://localhost:8080](http://localhost:8080)
- Backend API: [http://localhost:8000](http://localhost:8000)

## API Endpoints

### Auth
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

### Research Projects
- `GET /api/v1/projects`
- `POST /api/v1/projects`
- `GET /api/v1/projects/{id}`
- `PATCH /api/v1/projects/{id}`
- `DELETE /api/v1/projects/{id}`

### Documents
- `GET /api/v1/projects/{project_id}/documents`
- `POST /api/v1/projects/{project_id}/documents` (multipart)
- `GET /api/v1/projects/{project_id}/documents/{id}`
- `DELETE /api/v1/projects/{project_id}/documents/{id}`
- `GET /api/v1/projects/{project_id}/documents/{id}/download`

## Running Tests

Ensure PostgreSQL is running and migrations are applied:

```bash
cd backend
pytest -v
```

## Environment Variables

See [`.env.example`](.env.example) for all configuration options.

**Backend:** `DATABASE_URL`, `JWT_SECRET_KEY`, `STORAGE_ROOT`, `CORS_ORIGINS`, `MAX_UPLOAD_SIZE_MB`

**Frontend:** `VITE_API_BASE_URL`

### LLM Providers (Phase 4 RAG Chat)

InsightForge AI is **provider-agnostic**. Switch providers by changing `LLM_PROVIDER` in `backend/.env` — no code changes required.

| Variable | Description |
|----------|-------------|
| `LLM_PROVIDER` | `gemini` or `openrouter` (also `openai` when configured) |
| `GEMINI_API_KEY` | Required when `LLM_PROVIDER=gemini` |
| `GEMINI_MODEL` | Default: `gemini-2.0-flash` |
| `OPENROUTER_API_KEY` | Required when `LLM_PROVIDER=openrouter` |
| `OPENROUTER_MODEL` | Default: `deepseek/deepseek-chat-v3-0324` |

#### Gemini setup

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-2.0-flash
```

Get a key from [Google AI Studio](https://aistudio.google.com/apikey).

#### OpenRouter setup

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your-openrouter-key
OPENROUTER_MODEL=deepseek/deepseek-chat-v3-0324
```

Other OpenRouter model examples:

- `openai/gpt-4o-mini`
- `anthropic/claude-3.5-sonnet`
- `google/gemini-2.0-flash-exp`

Get a key from [OpenRouter](https://openrouter.ai/keys).

#### Switching providers

1. Update `LLM_PROVIDER` and the matching API key in `backend/.env`
2. Restart the backend (`uvicorn`)
3. Verify with `POST /api/v1/llm/test` (requires login)

The RAG pipeline (retrieval → context → LLM → answer) works identically regardless of provider.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md)
- [USER_GUIDE.md](USER_GUIDE.md)

## Current Platform Scope

Implemented:
- User authentication (JWT + bcrypt)
- Research project CRUD
- Document upload, list, download, delete
- Local file storage
- pgvector extension enabled (ready for Phase 2 embeddings)

## Phase 2 Scope

Implemented:
- Document processing pipeline (PDF, DOCX, TXT, CSV)
- OCR fallback for scanned PDFs (EasyOCR)
- Table extraction (pdfplumber + pandas)
- Processing logs and metadata
- Document detail page with Overview / Text / Tables / Metadata tabs

See [PHASE2_DOCUMENT_INTELLIGENCE.md](PHASE2_DOCUMENT_INTELLIGENCE.md) for full details.

Not yet implemented:
- Research gap analysis, agents, knowledge graph

## LLM API

- `POST /api/v1/llm/test` — verify active provider connection (auth required)
- `POST /api/v1/chat/project/{id}` — grounded RAG chat
- `POST /api/v1/chat/document/{id}` — document-scoped chat

See [PHASE4_RAG_ASSISTANT.md](PHASE4_RAG_ASSISTANT.md) for RAG chat details.

## Phase 5 Scope

Implemented:
- Automatic structured knowledge extraction after document indexing
- `document_knowledge` table (JSONB) with document-type-adaptive fields
- AI Insights tab on document detail page
- Grounded quick actions (summaries, study notes, flashcards, MCQs, etc.)
- Confidence + evidence + citations on all AI responses

API:
- `GET /api/v1/projects/{id}/documents/{id}/insights`
- `POST /api/v1/projects/{id}/documents/{id}/insights/regenerate`
- `POST /api/v1/projects/{id}/documents/{id}/insights/action`

See [PHASE5_AI_KNOWLEDGE_EXTRACTION.md](PHASE5_AI_KNOWLEDGE_EXTRACTION.md) for full details.

## Phase 6 Scope

Implemented:
- Project-level knowledge base (aggregates all document knowledge)
- Cross-document chat with diverse per-document retrieval
- Document comparison (structured field tables)
- Trend analysis (topics, algorithms, technologies, datasets)
- Research gap analysis with evidence citations
- Recommendation engine grounded in project documents
- Project synthesis (executive summary, consensus, disagreements)
- Project Insights dashboard (`/projects/:id/insights`)
- PDF and DOCX report export

API:
- `GET/POST /api/v1/projects/{id}/intelligence/*`
- `POST /api/v1/projects/{id}/intelligence/compare`
- `GET /api/v1/projects/{id}/intelligence/export`

See [PHASE6_RESEARCH_INTELLIGENCE.md](PHASE6_RESEARCH_INTELLIGENCE.md) for full details.

Not yet implemented:
- Knowledge graph visualization, auto-analysis on upload

## Phase 6.5 Scope

RAG quality and UX improvements (no new features):

- Relaxed confidence gate — answers with medium/low retrieval instead of refusing
- Rewritten grounded chat prompts with multi-doc synthesis and citations
- Semantic search: % match, keyword highlights, document grouping
- Retrieval debug inspector with timing metrics and optional LLM simulation
- Chat UX: typing indicator, copy, regenerate, collapsible sources

See [PHASE6.5_RAG_QUALITY.md](PHASE6.5_RAG_QUALITY.md) for full details.

## License

Proprietary — InsightForge AI
