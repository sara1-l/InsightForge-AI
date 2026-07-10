# Phase 6.5 — RAG Quality & UX Improvement

## Root Cause Analysis

| Issue | Root Cause |
|-------|------------|
| **"Cannot find evidence" too often** | Hard pre-LLM gate: if top chunk `< 0.35` similarity, LLM was **never called** |
| **LLM also refused valid context** | System prompt mandated exact refusal phrase even when chunks were provided |
| **Strict confidence thresholds** | High=0.65, medium=0.35 too aggressive for MiniLM embeddings on short queries |
| **Weak citations** | No similarity %, short excerpts, no per-paragraph citation guidance |
| **Search UX** | Raw scores, no keyword highlights, no document grouping |
| **Debug gaps** | No pipeline inspector, no timing metrics, limited per-document stats |

---

## Improvements Made

### 1. Research Chat (`chat_service.py`, `prompts.py`, `confidence.py`)

- **Removed hard retrieval gate** — LLM always called when chunks score above `confidence_refuse_threshold` (0.12)
- **Rewrote system prompt** — synthesize multi-doc context, cite [Source N], partial answers allowed
- **Tiered confidence**:
  - High (≥0.55): normal answer
  - Medium (≥0.28): answer + disclaimer
  - Low (≥0.12): answer + stronger disclaimer
  - Refuse only (<0.12 or no chunks)
- **LLM retry** if model refuses despite having context
- **Intent detection** from message text (methodology, limitations, compare, etc.)
- **Expanded quick actions** in frontend (12 actions)
- **UX**: typing indicator, copy response, regenerate, collapsible citations, open source doc links

### 2. Semantic Search (`retrieval/ranking.py`, `retrieval_service.py`)

- **Enriched results**: rank, similarity %, match highlights, char/token counts
- **Document grouping** via `grouped_results` in API response
- **Verified cosine math**: `similarity = 1 - cosine_distance` (unchanged, correct)
- **Frontend**: % match badges, keyword highlighting, grouped/flat views, open document links

### 3. Retrieval Debug Dashboard

- **Expanded project stats**: avg chunk size, avg chunks per document
- **Per-document stats**: avg chunk size, processing time, extraction method
- **Chunk inspector**: token estimate, embedding status
- **New `POST /projects/{id}/retrieval/inspect`**:
  - Query embedding preview
  - Retrieval timing (embedding_ms, retrieval_ms, total_ms)
  - Ranked chunks with highlights
  - LLM context preview (chars, tokens)
  - Optional LLM simulation with provider/model/timing

### 4. Configuration

| Setting | Before | After |
|---------|--------|-------|
| `confidence_high_threshold` | 0.65 | 0.55 |
| `confidence_medium_threshold` | 0.35 | 0.28 |
| `confidence_refuse_threshold` | (gate at medium) | 0.12 |
| `chat_retrieval_top_k` | 8 | 10 |

---

## Before vs After

| Scenario | Before | After |
|----------|--------|-------|
| Top chunk 30% match | Instant refusal, no LLM | LLM answer + medium disclaimer |
| Top chunk 15% match | Refusal | LLM answer + low disclaimer |
| Top chunk 8% match | Refusal | Refusal (no useful context) |
| Multi-doc chat | Often single-doc dominated | Diverse per-document retrieval |
| Search results | Flat list, raw 0.42 | Grouped by doc, "42.0% Match", highlights |
| Debug | Basic chunk list | Full pipeline inspector with timings |

---

## Testing

`tests/test_rag_quality.py` + updated `tests/test_chat.py`:

- Confidence tier logic
- Chat answers with medium-confidence chunks (no refusal)
- Semantic search highlights + grouping
- Retrieval inspect endpoint
- Match highlight extraction
- Document grouping

Run: `pytest tests/test_chat.py tests/test_rag_quality.py -v`

---

## Known Limitations

- **No streaming** — responses remain synchronous (typing indicator only)
- **Keyword highlights** — simple term overlap, not semantic highlighting
- **LLM may still refuse** — retry helps but not guaranteed on all providers
- **Embedding model ceiling** — MiniLM scores rarely exceed 0.7 even for good matches
- **Regenerate** — resends same message (no true re-sampling control)

---

## Files Changed

**Backend:** `chat/confidence.py`, `chat/prompts.py`, `services/chat_service.py`, `retrieval/ranking.py`, `services/retrieval_service.py`, `services/retrieval_debug_service.py`, `api/v1/endpoints/retrieval.py`, `schemas/search.py`, `core/config.py`

**Frontend:** `ResearchChatPage.tsx`, `SemanticSearchPage.tsx`, `RetrievalDebugPage.tsx`, `types/search.ts`, `types/chat.ts`, search hooks/api

**Tests:** `tests/test_rag_quality.py`, `tests/test_chat.py`
