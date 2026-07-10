# Phase 5 — AI Knowledge Extraction

## Objective

Transform InsightForge AI from a "chat with PDF" tool into an **AI Research Analyst** that automatically understands each uploaded document and extracts structured, queryable knowledge.

Single-document depth only — no trend analysis, gap analysis, recommendations, knowledge graph, or multi-document comparison (reserved for Phase 6+).

---

## 1. Architecture Changes

### End-to-end pipeline

```
Document Upload
    ↓
Text / Table Extraction (Phase 2)
    ↓
Chunking + Embeddings + pgvector Index (Phase 3)
    ↓
LLM Structured Knowledge Extraction (Phase 5)  ← NEW
    ↓
Store JSON in document_knowledge (PostgreSQL JSONB)
    ↓
AI Insights UI + Grounded Quick Actions
```

### New modules

| Layer | Path | Role |
|-------|------|------|
| Schemas | `backend/app/schemas/knowledge.py` | `ExtractedKnowledgeSchema`, insight action types |
| Model | `backend/app/models/document_knowledge.py` | `DocumentKnowledge` with JSONB `knowledge_data` |
| Prompts | `backend/app/knowledge/prompts.py` | Extraction + quick-action prompt templates |
| Service | `backend/app/services/knowledge_extraction_service.py` | Extraction, regenerate, grounded actions |
| Migration | `backend/alembic/versions/006_document_knowledge.py` | Table + processing log enum values |
| API | `backend/app/api/v1/endpoints/documents.py` | Insights endpoints on documents router |
| Frontend | `frontend/src/features/insights/` | AI Insights tab, cards, quick actions |
| Types | `frontend/src/types/knowledge.ts` | Shared TypeScript types |

### Design decisions

1. **Post-indexing hook** — Knowledge extraction runs after successful indexing in `pipeline.py`, so retrieval is ready for quick actions immediately.
2. **Structured LLM output** — Uses `llm_service.generate_structured_response()` with Pydantic `ExtractedKnowledgeSchema` for validated JSON (not free-form text parsing).
3. **Non-blocking failures** — Extraction errors mark `document_knowledge.status = failed` but do **not** fail the document itself (upload/OCR/indexing remain `completed`).
4. **Null over hallucination** — Extraction prompt requires `null` for unsupported fields; quick actions reuse Phase 4 retrieval gate + grounded prompts.
5. **Document-type adaptation** — `document_type` enum drives `type_specific` JSON (revenue/risks for business, architecture for tech docs, topics/definitions for study notes).
6. **One row per document** — `document_knowledge.document_id` is unique; regenerate overwrites `knowledge_data`.
7. **Truncation** — First 12,000 characters sent to LLM (`knowledge_extraction_max_chars`) to control cost/latency on long documents.

---

## 2. Database Changes

### Table: `document_knowledge`

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `document_id` | UUID (FK, unique) | One knowledge record per document |
| `status` | `knowledge_status` enum | pending / processing / completed / failed |
| `confidence` | VARCHAR(16) | high / medium / low (extraction quality heuristic) |
| `low_confidence` | BOOLEAN | Flag for sparse or weak extraction |
| `knowledge_data` | JSONB | Full structured extraction payload |
| `error_message` | TEXT | Failure reason when status = failed |
| `created_at`, `updated_at` | TIMESTAMPTZ | Audit timestamps |

### Processing log events (enum extension)

- `knowledge_extraction_started`
- `knowledge_extraction_completed`
- `knowledge_extraction_failed`

### JSON schema (stored in `knowledge_data`)

Core fields: `main_topic`, `document_type`, `problem_statement`, `objectives`, `methodology`, `technologies_used`, `dataset_used`, `algorithms_mentioned`, `key_findings`, `results`, `important_numbers`, `limitations`, `future_work`, `keywords`, `named_entities`, `references`.

Type-specific nested object (`type_specific`):

| Document type | Fields |
|---------------|--------|
| `business_report` | `revenue`, `growth`, `risks` |
| `technical_documentation` | `architecture`, `components`, `workflow` |
| `study_notes` | `topics`, `definitions`, `important_concepts` |
| `research_paper` | Emphasis on methodology/dataset/results in core fields |

---

## 3. Knowledge Extraction Pipeline

### Trigger

Automatic after `indexing_service.index_document()` in `DocumentProcessingPipeline.process_document()`.

### Flow (`KnowledgeExtractionService.extract_document`)

1. Verify document `status == completed` and has `extracted_text`
2. Upsert `DocumentKnowledge` row → `processing`
3. Truncate text to 12k chars
4. Call LLM with `EXTRACTION_SYSTEM_PROMPT` + document title/filename/text
5. Validate response as `ExtractedKnowledgeSchema`
6. Compute extraction confidence heuristic (field population + text length)
7. Persist JSONB → `completed` (or `failed` on error)

### Extraction confidence heuristic

| Condition | Confidence |
|-----------|------------|
| ≥3 core fields populated + text > 500 chars | high |
| ≥1 field + text > 150 chars | medium (low flag if <2 fields) |
| Otherwise | low |

---

## 4. Prompt Design

### Extraction system prompt (`knowledge/prompts.py`)

- Grounded in document text only
- Return `null` for unsupported fields
- Classify `document_type` into 5 categories
- Populate `type_specific` based on detected type
- Infer structure even without headings

### Quick actions (11 actions)

**Summaries:** explain_beginner, technical_summary, executive_summary, bullet_summary, five_key_takeaways

**Utilities:** study_notes, revision_notes, flashcards, mcqs, interview_questions, presentation_outline

Each action:
1. Uses a tailored retrieval query (`ACTION_RETRIEVAL_QUERIES`)
2. Applies Phase 4 confidence gate
3. Uses action-specific system prompt + retrieved context
4. Returns content + confidence + citations

---

## 5. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/projects/{id}/documents/{id}/insights` | Fetch structured knowledge |
| `POST` | `/api/v1/projects/{id}/documents/{id}/insights/regenerate` | Re-run extraction |
| `POST` | `/api/v1/projects/{id}/documents/{id}/insights/action` | Run grounded quick action |

Action request body: `{ "action": "flashcards" }`

---

## 6. Frontend Implementation

### AI Insights tab

Added to `DocumentDetailPage` as **AI Insights** tab (`/projects/:id/documents/:id`).

### UI features

- Card layout: Overview, Problem, Methodology, Results, Limitations, Future Work, Technologies, Keywords, Entities
- Type-specific card when `type_specific` has data
- Confidence banner (high / medium / low)
- Copy buttons per section
- Download structured JSON
- Re-extract button
- Quick Actions panel (summaries + study utilities)
- Action results with confidence, evidence excerpts, citations
- Polls while status is `pending` or `processing`

---

## 7. Testing Report

### Automated tests (`tests/test_knowledge_extraction.py`)

| Test | Document type | Result |
|------|---------------|--------|
| `test_pipeline_extracts_research_paper_knowledge` | Research paper | ✅ methodology, dataset, API 200 |
| `test_business_report_type_specific_fields` | Business report | ✅ revenue, growth, risks |
| `test_technical_documentation_type_specific_fields` | Technical docs | ✅ architecture, components |
| `test_study_notes_type_specific_fields` | Study notes | ✅ topics, definitions |
| `test_insight_action_returns_grounded_response` | Research paper | ✅ content + citations |
| `test_regenerate_insights` | Research paper | ✅ completed status |

### Full suite

**48/48 backend tests passed** (including Phase 5).

### Manual verification checklist

1. Upload a research PDF → open AI Insights → verify methodology/results sections
2. Upload business report text → verify revenue/growth/risks card
3. Upload technical doc → verify architecture/components
4. Upload study notes → verify topics/definitions
5. Run "Explain Like I'm a Beginner" → verify citations appear
6. Download JSON → verify valid structured output

---

## 8. Known Limitations

| Limitation | Notes |
|------------|-------|
| **12k char truncation** | Very long documents may miss content beyond the first ~12k characters during extraction |
| **Synchronous extraction** | Runs inline after indexing; large docs add latency to processing |
| **Heuristic confidence** | Extraction confidence is rule-based, not LLM self-assessment |
| **No streaming** | Quick actions return full responses at once |
| **Single-pass extraction** | No iterative refinement or section-by-section analysis |
| **LLM provider dependency** | Extraction quality varies by model; failures stored but document remains usable |
| **Pre-Phase-5 documents** | Existing documents need "Re-extract" or re-upload to populate knowledge |
| **English-optimized prompts** | Non-English documents may extract less reliably |

---

## 9. Out of Scope (Phase 6+)

- Trend analysis across documents
- Research gap analysis
- Recommendations engine
- Knowledge graph visualization
- Multi-document comparison

---

## 10. Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `LLM_PROVIDER` | `gemini` | Provider for extraction + actions |
| `knowledge_extraction_max_chars` | `12000` | Max text sent to extraction LLM |

Restart backend after `.env` changes.

---

## Files Changed / Added

**Backend:** `schemas/knowledge.py`, `models/document_knowledge.py`, `knowledge/prompts.py`, `services/knowledge_extraction_service.py`, `processing/pipeline.py`, `api/v1/endpoints/documents.py`, migration `006`, tests

**Frontend:** `types/knowledge.ts`, `features/insights/*`, `DocumentDetailPage.tsx` (AI Insights tab)
