# Phase 4 — Grounded RAG Assistant

## Objective

Build a reliable, grounded AI research assistant that answers **only** from retrieved document content — with citations, confidence scoring, and hallucination prevention.

No research gap analysis, agents, or knowledge graph in this phase.

---

## 1. Architecture Changes

### RAG pipeline

```
User Question
    ↓
Generate Query Embedding (Phase 3)
    ↓
Retrieve Top-K Chunks (pgvector, project or document scope)
    ↓
Compute Confidence Score
    ↓
Build Grounded Context + Prompt
    ↓
LLM Generate (Gemini / OpenAI / OpenRouter)
    ↓
Return Answer + Citations + Confidence
    ↓
Persist Chat History (PostgreSQL)
```

### New modules

| Layer | Path | Role |
|-------|------|------|
| LLM abstraction | `backend/app/llm/` | Provider protocol + Gemini/OpenAI/OpenRouter |
| Prompts | `backend/app/chat/prompts.py` | Grounded system prompt, action templates |
| Confidence | `backend/app/chat/confidence.py` | Score + citation builder |
| Chat service | `backend/app/services/chat_service.py` | Full RAG orchestration |
| Models | `backend/app/models/chat.py` | `ChatSession`, `ChatMessage` |
| API | `backend/app/api/v1/endpoints/chat.py` | Chat endpoints |
| Frontend | `frontend/src/features/chat/` | Research Chat UI |

### Design decisions

1. **Provider abstraction** — `LLMProvider` protocol with factory pattern; swap via `LLM_PROVIDER` env var without code changes.
2. **Retrieval gate** — if top chunk similarity < medium threshold, skip LLM and return evidence-not-found message (prevents hallucination on weak retrieval).
3. **Strict prompt** — system prompt forbids outside knowledge; requires exact fallback phrase when context is insufficient.
4. **Citations from retrieval** — citations are built from retrieved chunks (not LLM-generated), ensuring traceability.
5. **Session persistence** — conversations stored in DB for history and multi-turn context (last 6 messages).
6. **Document vs project scope** — same pipeline, filtered retrieval by `document_id` when scoped.

---

## 2. Gemini Integration

### Configuration (`.env`)

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-2.0-flash

# Alternatives:
# LLM_PROVIDER=openai
# OPENAI_API_KEY=...
# OPENAI_MODEL=gpt-4o-mini

# LLM_PROVIDER=openrouter
# OPENROUTER_API_KEY=...
# OPENROUTER_MODEL=google/gemini-2.0-flash-exp:free
```

**Never hardcode API keys** — all loaded via `pydantic-settings` from environment.

### Dependencies

- `google-genai` — Gemini SDK
- `openai` — OpenAI + OpenRouter (OpenAI-compatible API)

### Apply migration

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
```

---

## 3. Prompt Design

### Base system prompt (hallucination prevention)

```
- Answer ONLY from RETRIEVED CONTEXT
- Do NOT use outside knowledge
- If insufficient context, respond EXACTLY:
  "I cannot find sufficient evidence in the uploaded documents."
- Refer to sources as [Source 1], [Source 2], etc.
```

### User prompt structure

```
RETRIEVED CONTEXT:
[Source 1] Document: {title} | Chunk {n}
{chunk_text}
...

RECENT CONVERSATION: (optional, last 6 turns)

USER QUESTION:
{question}
```

### Special action prompts

Each quick action adds a task-specific instruction (summarize, key findings, MCQs, etc.) while keeping the same grounding rules.

---

## 4. Citation Strategy

Citations are **retrieval-derived**, not LLM-generated:

```json
{
  "document_id": "...",
  "document_title": "Research Paper",
  "chunk_id": "...",
  "chunk_index": 4,
  "similarity_score": 0.82
}
```

Displayed in UI as:

```
Source: Research Paper — Chunk 5 — 82.0% match
```

Every assistant message includes the citation list from chunks used in retrieval.

---

## 5. Confidence Scoring

| Level | Criteria | UI |
|-------|----------|-----|
| **high** | Top score ≥ 0.65 AND avg top-3 ≥ 0.35 | Green badge |
| **medium** | Top score ≥ 0.35 | Yellow badge |
| **low** | Weak/no retrieval | Red badge + warning |

When `low_confidence = true`:
- User sees: *"Low retrieval quality — answer may be incomplete"*
- If retrieval is too weak, LLM is skipped entirely → evidence-not-found response

Configurable via:
- `CONFIDENCE_HIGH_THRESHOLD=0.65`
- `CONFIDENCE_MEDIUM_THRESHOLD=0.35`

---

## 6. Chat UI

### Routes

| Route | Scope |
|-------|-------|
| `/projects/:id/chat` | All project documents |
| `/projects/:projectId/documents/:documentId/chat` | Single document |

### Features

- Question input with conversation history
- **Quick actions:** Explain, Summarize, Key Findings, Important Numbers, Notes, MCQs, Interview Questions
- **Citations** on every assistant reply
- **Confidence badge** (high / medium / low)
- Low-confidence warning banner

Access from project detail → **Research Chat**, or document detail → **Chat with this document**.

---

## 7. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/chat` | General chat (requires `project_id` in body) |
| POST | `/api/v1/chat/project/{project_id}` | Project-scoped chat |
| POST | `/api/v1/chat/document/{document_id}` | Document-scoped chat |
| GET | `/api/v1/chat/history?session_id=` | Conversation history |
| GET | `/api/v1/chat/sessions?project_id=` | List sessions |

### Request example

```json
POST /api/v1/chat/project/{project_id}
{
  "message": "What methodology was used?",
  "session_id": "optional-uuid-for-continuing",
  "action": "chat"
}
```

### Response example

```json
{
  "session_id": "...",
  "message": {
    "role": "assistant",
    "content": "The study applied mixed-methods research...",
    "confidence": "high",
    "low_confidence": false,
    "citations": [
      {
        "document_title": "Methods Paper",
        "chunk_index": 0,
        "similarity_score": 0.78
      }
    ]
  }
}
```

---

## 8. Testing Report

### Test file: `backend/tests/test_chat.py`

| Test | Result |
|------|--------|
| Project chat answers from documents | ✅ PASS |
| Out-of-scope → evidence-not-found | ✅ PASS |
| Document-scoped chat | ✅ PASS |
| Chat history persisted | ✅ PASS |
| Quick action (key findings) | ✅ PASS |

**5/5 chat tests passed**

Tests use `FakeLLMProvider` and `FakeEmbeddingService` — no API keys or model downloads required in CI.

### Verified behaviors

- Answers grounded in uploaded content
- Out-of-scope questions return *"I cannot find sufficient evidence..."*
- Citations include document name, chunk index, similarity score
- Confidence levels assigned correctly
- Multi-turn history works
- Document-scoped vs project-scoped retrieval

---

## 9. Known Limitations

| Limitation | Notes |
|------------|-------|
| **No streaming** | Responses are synchronous; streaming can be added in Phase 5 |
| **English-focused** | Embedding model (`all-MiniLM-L6-v2`) optimized for English |
| **Context window** | Top-K chunks (default 8) × ~800 chars ≈ 6K chars context |
| **First Gemini call** | Requires valid `GEMINI_API_KEY`; fails gracefully with 400 if missing |
| **Re-indexing required** | Documents uploaded before Phase 3 need reindex before chat works |
| **No agent tools** | Single-shot RAG; no multi-step reasoning or external tools |
| **Citation granularity** | Chunk-level only (not page/paragraph) |

---

## Setup Checklist

1. `alembic upgrade head` (migration `005_chat_sessions`)
2. Set `GEMINI_API_KEY` in `backend/.env`
3. Restart backend
4. Upload documents → wait for processing + indexing
5. Open project → **Research Chat**
6. Ask questions grounded in your documents

---

## Out of Scope (Future Phases)

- Research gap analysis
- Recommendations / trend analysis
- Multi-agent orchestration
- Knowledge graph
- Response streaming
- Cross-project search

Phase 4 delivers a **reliable grounded RAG assistant** ready for advanced research features.
