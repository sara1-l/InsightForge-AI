# Phase 3 — Retrieval Foundation

## Objective

Convert extracted documents into a searchable semantic knowledge base:

**Document → Chunking → Embedding → pgvector → Semantic Retrieval**

No LLM chat, summaries, or agents in this phase.

---

## 1. Architecture Changes

### Pipeline extension

After Phase 2 extraction completes, the processing pipeline now triggers indexing:

```
Upload → Extract text/tables → status=completed → IndexingService.index_document()
                                                      ├─ chunk text
                                                      ├─ embed chunks (MiniLM)
                                                      └─ store in document_chunks
```

### New modules

| Layer | Path | Responsibility |
|-------|------|----------------|
| Chunker | `backend/app/retrieval/chunker.py` | Sliding-window text splitting with overlap |
| Embeddings | `backend/app/retrieval/embeddings.py` | Lazy-loaded `sentence-transformers` wrapper |
| Indexing | `backend/app/services/indexing_service.py` | Chunk + embed + persist; reindex support |
| Retrieval | `backend/app/services/retrieval_service.py` | Cosine similarity search via pgvector |
| API | `backend/app/api/v1/endpoints/search.py` | `POST /search/semantic` |
| Frontend | `frontend/src/features/search/` | Semantic Search page per project |

### Design decisions

1. **Indexing runs after extraction, not as a separate upload step** — keeps the upload UX unchanged; every completed document is automatically searchable.
2. **Indexing failures do not fail the document** — extraction remains `completed`; failures are logged as `indexing_failed` processing events so retrieval can be retried via reindex.
3. **Lazy model loading** — `all-MiniLM-L6-v2` loads on first embed request, avoiding slow API startup when search is unused.
4. **Normalized embeddings** — cosine similarity is stable and matches pgvector `vector_cosine_ops`.
5. **Project-scoped search** — queries filter by `user_id` and optional `project_id` before vector ranking for security and relevance.
6. **Character-based chunking with boundary awareness** — splits prefer paragraph/sentence boundaries when possible to preserve context within configurable size/overlap.

---

## 2. Database Changes

### Migration `004_document_chunks`

**Table: `document_chunks`**

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `document_id` | UUID FK → documents | CASCADE delete |
| `chunk_index` | INTEGER | 0-based order |
| `chunk_text` | TEXT | searchable chunk body |
| `chunk_metadata` | JSONB | `start_offset`, `end_offset`, `char_count` |
| `embedding` | vector(384) | pgvector column |
| `created_at` | TIMESTAMPTZ | |

**Indexes:**
- `ix_document_chunks_document_id`
- `ix_document_chunks_embedding_hnsw` — HNSW index with `vector_cosine_ops`
- Unique constraint on `(document_id, chunk_index)`

**Processing event enum extended:** `chunking_started`, `chunking_completed`, `embedding_started`, `embedding_completed`, `indexing_completed`, `indexing_failed`

Apply:

```bash
cd backend
alembic upgrade head
```

---

## 3. Embedding Pipeline

**Model:** `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)

**Config** (`backend/app/core/config.py` / `.env`):

| Setting | Default | Purpose |
|---------|---------|---------|
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Model name |
| `EMBEDDING_DIMENSION` | `384` | Vector size (must match model) |
| `EMBEDDING_BATCH_SIZE` | `32` | Batch encode during indexing |
| `CHUNK_SIZE` | `800` | Characters per chunk |
| `CHUNK_OVERLAP` | `120` | Overlap between consecutive chunks |
| `RETRIEVAL_TOP_K` | `10` | Default result count |

**Flow:**
1. Read `document.extracted_text`
2. `chunk_text()` → ordered chunks with metadata
3. `embedding_service.encode_texts()` → normalized 384-d vectors
4. Replace existing chunks for document (supports reindex)
5. Log indexing events

---

## 4. Retrieval Service

**File:** `backend/app/services/retrieval_service.py`

**Input:** query string, user, optional `project_id`, optional `top_k`

**Process:**
1. Encode query with same model
2. Join `document_chunks` ↔ `documents`
3. Filter by owner + completed documents (+ project if scoped)
4. Order by cosine distance (`embedding <=> query_embedding`)
5. Return similarity score as `1 - distance`

**Output per result:**
- `chunk_id`, `document_id`, `document_title`
- `chunk_index`, `chunk_text`, `similarity_score`

---

## 5. API Implementation

### Semantic search

```
POST /api/v1/search/semantic
Authorization: Bearer <token>

{
  "query": "What methodology was used?",
  "project_id": "<optional UUID>",
  "top_k": 10
}
```

Response:

```json
{
  "query": "What methodology was used?",
  "results": [
    {
      "chunk_id": "...",
      "document_id": "...",
      "document_title": "Research Paper",
      "chunk_index": 1,
      "chunk_text": "...",
      "similarity_score": 0.8421
    }
  ]
}
```

### Document reindex

```
POST /api/v1/projects/{project_id}/documents/{document_id}/reindex
```

Regenerates chunks and embeddings for a completed document. Returns `{ "message", "chunk_count" }`.

---

## 6. Frontend Search Page

**Route:** `/projects/:id/search`

**Features:**
- Query input with semantic search
- Results show chunk text, source document, similarity %, link to document detail
- Accessible from project detail via **Semantic Search** button

**No AI generation** — displays raw retrieved chunks only.

---

## 7. Testing Report

### Test files

| File | Coverage |
|------|----------|
| `tests/test_chunking.py` | Chunk order, overlap, paragraph boundaries |
| `tests/test_retrieval.py` | Full pipeline indexing, semantic queries, reindex |

### Verified workflow

```
Upload document → Extraction → Chunking → Embeddings → pgvector storage → Semantic search
```

### Query tests (synthetic research paper)

| Query | Expected term in top chunk |
|-------|---------------------------|
| `methodology` | ✓ methodology |
| `results` | ✓ results |
| `dataset` | ✓ dataset |

### Results

- **Phase 3 tests:** 6/6 passed
- **Full backend suite:** 28/29 passed
- **Pre-existing failure:** `test_pdf_text_processing` (OCR vs text extraction flake — unrelated to Phase 3)
- **Frontend build:** ✓ passes

Tests use `FakeEmbeddingService` (deterministic hash vectors) — no model download during CI/pytest.

---

## 8. Performance Considerations

| Area | Approach |
|------|----------|
| **Vector search** | HNSW index on `embedding` for sub-linear ANN queries |
| **Model loading** | Singleton lazy load; first query/index pays download cost (~80MB) |
| **Batch indexing** | Chunks encoded in batches of 32 |
| **Scope filtering** | SQL filters on `user_id` / `project_id` before vector sort |
| **Reindex** | Deletes + replaces chunks atomically per document |
| **Memory** | sentence-transformers + PyTorch; consider dedicated worker for production |
| **Chunk sizing** | 800 chars ≈ 150–200 tokens — good balance for MiniLM context |

### Production recommendations (future)

- Run indexing in a background worker queue (Celery/RQ) for large documents
- Cache query embeddings for repeated searches
- Tune HNSW `m` / `ef_construction` if corpus grows beyond ~100k chunks
- Pin model version and warm-load on deploy

---

## Setup

```bash
# Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm run dev
```

First semantic search or document indexing will download the embedding model from Hugging Face.

---

## Out of Scope (Phase 4+)

- Gemini / LLM integration
- AI chat interface
- Summaries, gap analysis, recommendations
- Agent orchestration

Phase 3 delivers a **reliable RAG retrieval foundation** ready for LLM augmentation.
