# Phase 6 — Multi-Document Research Intelligence

## Objective

Evolve InsightForge AI from single-document analysis into a **Research Intelligence Platform** that synthesizes knowledge across all documents in a project — with comparisons, trends, gap analysis, recommendations, and exportable reports.

---

## 1. Architecture Changes

### Intelligence pipeline

```
Research Project (Knowledge Base)
    ↓
Per-Document Knowledge (Phase 5 JSONB) + Chunk Embeddings (Phase 3)
    ↓
Project Intelligence Engine
    ├── Trend Analysis (deterministic aggregation)
    ├── Document Comparison (structured field diff)
    ├── Knowledge Synthesis (LLM + retrieval evidence)
    ├── Research Gap Analysis (LLM structured + citations)
    └── Recommendation Engine (LLM grounded in gaps + corpus)
    ↓
Cached Snapshot (project_intelligence JSONB)
    ↓
Project Insights Dashboard + PDF/DOCX Export
```

### New modules

| Layer | Path | Role |
|-------|------|------|
| Schemas | `backend/app/schemas/project_intelligence.py` | Snapshot, comparison, trends, gaps, recommendations |
| Model | `backend/app/models/project_intelligence.py` | Cached project analysis snapshot |
| Knowledge base | `backend/app/analysis/knowledge_base.py` | Load/aggregate per-document knowledge |
| Trends & comparison | `backend/app/analysis/trends.py` | Deterministic cross-doc analytics |
| LLM schemas | `backend/app/analysis/llm_schemas.py` | Structured synthesis/gap/rec outputs |
| Prompts | `backend/app/analysis/prompts.py` | Multi-doc grounded prompts |
| Engine | `backend/app/services/project_intelligence_service.py` | Orchestration + export |
| Persistence | `backend/app/services/project_intelligence_persistence.py` | DB cache layer |
| API | `backend/app/api/v1/endpoints/intelligence.py` | Intelligence endpoints |
| Frontend | `frontend/src/features/intelligence/` | Project Insights dashboard |

### Design decisions

1. **Hybrid analytics** — Trends/comparisons use deterministic aggregation of Phase 5 structured knowledge (fast, reproducible). Synthesis/gaps/recommendations use LLM with retrieval evidence (grounded, adaptive).
2. **Diverse retrieval** — `semantic_search_diverse()` returns top-K chunks **per document** so one document does not dominate cross-doc answers.
3. **Cached snapshots** — Full analysis stored in `project_intelligence.snapshot_data` JSONB; dashboard reads cache, regenerate via `POST .../analyze`.
4. **Explicit disagreements** — Synthesis prompt requires listing contradictions instead of silently merging conflicting findings.
5. **Evidence everywhere** — Gaps, recommendations, synthesis, and comparisons include document-level citations.
6. **Non-destructive** — Analysis failure marks `project_intelligence.status = failed`; documents remain usable.

---

## 2. Database Changes

### Table: `project_intelligence`

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `project_id` | UUID (FK, unique) | One intelligence record per project |
| `status` | `intelligence_status` enum | pending / processing / completed / failed |
| `snapshot_data` | JSONB | Full intelligence snapshot |
| `error_message` | TEXT | Failure reason |
| `created_at`, `updated_at` | TIMESTAMPTZ | Audit timestamps |

Migration: `007_project_intelligence`

---

## 3. Cross-Document Chat (Enhanced)

Project-scoped chat (`POST /api/v1/chat/project/{id}`) now uses **diverse retrieval** — top chunks from each document rather than global top-K (which could all come from one doc).

Citations enhanced with:
- Document name
- Chunk index
- Similarity score
- Text excerpt

System prompt updated to attribute claims to specific documents in multi-doc projects.

---

## 4. Document Comparison

`POST /api/v1/projects/{id}/intelligence/compare`

Compares 2–10 documents using structured knowledge fields:
Objectives, Methodology, Technologies, Dataset, Algorithms, Results, Limitations, Future Work

Returns:
- Side-by-side comparison table
- Auto-detected differences
- Retrieval-backed citations

---

## 5. Trend Analysis

Deterministic aggregation across all documents with extracted knowledge:

| Trend | Source |
|-------|--------|
| Common Topics | keywords + main topics |
| Algorithms | `algorithms_mentioned` |
| Technologies | `technologies_used` |
| Datasets | `dataset_used` |
| Limitations | `limitations` |
| Emerging Areas | `future_work` |

Displayed as bar charts on the Project Insights dashboard.

---

## 6. Research Gap Analysis

LLM structured output (`GapAnalysisLLMSchema`) with:
- Missing topics
- Weakly studied areas
- Contradictory findings
- Future opportunities

Each gap includes supporting document references and retrieval evidence. Returns `low_confidence` when evidence is weak.

---

## 7. Recommendation Engine

Grounded in identified gaps + corpus knowledge:
- Future research directions
- Suggested experiments
- Related topics
- Recommended papers (only from document references)
- Learning roadmap

---

## 8. Knowledge Synthesis

Project-level synthesis includes:
- Executive summary
- Key findings
- Consensus
- Disagreements (explicit)
- Important numbers
- Overall conclusion
- Citations

---

## 9. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/projects/{id}/intelligence` | Intelligence status + cached snapshot |
| `POST` | `/projects/{id}/intelligence/analyze` | Run full project analysis |
| `GET` | `/projects/{id}/intelligence/snapshot` | Full snapshot |
| `GET` | `/projects/{id}/intelligence/synthesis` | Project synthesis |
| `GET` | `/projects/{id}/intelligence/trends` | Trend analysis |
| `GET` | `/projects/{id}/intelligence/gaps` | Research gaps |
| `GET` | `/projects/{id}/intelligence/recommendations` | Recommendations |
| `POST` | `/projects/{id}/intelligence/compare` | Compare documents |
| `GET` | `/projects/{id}/intelligence/export?format=pdf\|docx` | Export report |

---

## 10. Frontend

**Route:** `/projects/:id/insights`

**Project Insights Dashboard cards:**
- Project Summary (synthesis)
- Research Trends (bar charts)
- Technologies / Algorithms / Concepts
- Research Gaps
- Recommendations
- Compare Documents (multi-select + table)

**Export:** PDF and DOCX buttons

**Project detail page:** Link to Project Insights

---

## 11. Testing

Tests in `tests/test_project_intelligence.py`:

| Test | Verifies |
|------|----------|
| `test_project_intelligence_analyze` | Full snapshot generation |
| `test_compare_documents` | Multi-doc comparison table |
| `test_trends_endpoint` | Trend API |
| `test_gaps_and_recommendations` | Gap + recommendation APIs |
| `test_cross_document_chat_cites_multiple_docs` | Cross-doc chat citations |
| `test_export_report_docx` | DOCX export |

Run: `pytest tests/test_project_intelligence.py -v` (requires PostgreSQL)

---

## 12. Known Limitations

| Limitation | Notes |
|------------|-------|
| **Manual analyze trigger** | Analysis does not auto-run on upload; click Analyze Project |
| **LLM cost/latency** | Full analysis makes 3+ LLM calls |
| **Requires Phase 5 knowledge** | Documents need completed knowledge extraction |
| **PDF export is basic** | Text-only PDF layout (not styled) |
| **No knowledge graph viz** | Graph visualization deferred |
| **English-optimized** | Multi-language corpora may analyze less reliably |
| **Snapshot staleness** | Re-analyze after adding new documents |

---

## 13. Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `project_intelligence_max_chunks` | `24` | Max evidence chunks for analysis |
| `project_intelligence_per_doc_k` | `2` | Chunks per document in diverse retrieval |

---

## Out of Scope

- Interactive knowledge graph visualization
- Real-time auto-sync on document upload (can be added as background job)
- External paper recommendations beyond document references
