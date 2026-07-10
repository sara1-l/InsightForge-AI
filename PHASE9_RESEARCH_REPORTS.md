# Phase 9 — AI Research Report & Literature Review Generator

Phase 9 adds an AI-powered research writing assistant that **synthesizes** information across project documents with **verified citations**, version history, editing, and multi-format export.

## Architecture

```
Document Knowledge (Phase 5) + Semantic Retrieval (Phase 4)
                    │
                    ▼
         Report Generation Pipeline
    ┌───────────────┼───────────────┐
    │               │               │
Evidence      Supplemental     Structured LLM
Retrieval     Context          (per report type)
(chunks)      (gaps/compare)   GeneratedReportLLM
                    │
                    ▼
            Quality Pass
    (citation validation, dedupe, normalize sections)
                    │
                    ▼
         Citation Formatter (IEEE/APA/MLA/Chicago)
                    │
                    ▼
    research_reports + research_report_versions (JSONB)
                    │
                    ▼
         Export Layer (PDF, DOCX, MD, HTML, JSON)
```

### Design decisions

| Decision | Rationale |
|----------|-----------|
| Reuse `ProjectKnowledgeBase` + `retrieval_service` | Same evidence pattern as Phase 6 intelligence; no changes to OCR/embeddings pipeline |
| Structured LLM output (`GeneratedReportLLM`) | Enforces section schema per report type; easier validation than free-form markdown |
| Supplemental context for gap/comparison types | Reuses `project_intelligence_engine` and `comparison_service` for structured tables without duplicating logic |
| Store full report as JSONB + separate `edited_content` | Enables preview, autosave edits, and export without re-running LLM |
| Version on every generate/regenerate | Supports audit trail and “regenerate with different prompt” |
| Citation keys from in-scope documents only | References are built from uploaded documents — never hallucinated external papers |
| Quality pass before persist | Strips invalid document citations, dedupes sentences, fills missing required sections with explicit “insufficient evidence” |

## Database schema (migration `010_research_reports`)

### `research_reports`

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| user_id, project_id | UUID | Ownership |
| report_type | enum | literature_review, project_report, research_gap, comparison, study_material, presentation |
| citation_style | enum | ieee, apa, mla, chicago |
| writing_style | enum | academic, technical, beginner_friendly, business, executive_summary, bullet_format |
| title | string | Display title |
| document_ids | JSONB | Optional subset; null = entire project |
| status | enum | pending, generating, completed, failed |
| current_version_number | int | Latest version |
| error_message | text | Failure detail |

### `research_report_versions`

| Column | Type | Description |
|--------|------|-------------|
| report_id | UUID | Parent report |
| version_number | int | Incrementing |
| content | JSONB | Generated structured report |
| edited_content | JSONB | User edits (autosaved) |
| quality_report | JSONB | Citation validation metadata |

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/projects/{project_id}/reports/generate` | Generate new report |
| GET | `/api/v1/projects/{project_id}/reports` | List project reports |
| GET | `/api/v1/reports/{report_id}` | Get report with current version |
| PATCH | `/api/v1/reports/{report_id}` | Autosave edited title/abstract/sections |
| POST | `/api/v1/reports/{report_id}/regenerate` | New version with optional style/prompt changes |
| GET | `/api/v1/reports/{report_id}/versions` | Version history |
| GET | `/api/v1/reports/{report_id}/export?format=` | Export (pdf, docx, markdown, html, json) |

## Report types & sections

- **Literature Review**: introduction, background, related_work, methodology_comparison, dataset_comparison, technology_comparison, research_trends, research_gaps, challenges, future_scope, conclusion, references
- **Project Report**: cover_page, abstract, executive_summary, objectives, key_findings, document_summary, ai_insights, methodology, comparisons, recommendations, references, appendix
- **Research Gap**: missing_topics, contradictory_findings, weakly_explored_areas, future_opportunities, references
- **Comparison**: methodology/dataset/algorithms/technologies/results/accuracy tables, advantages_limitations, future_work
- **Study Material**: study_notes, revision_notes, cheat_sheet, flashcards, mcqs, interview_questions, short_answer_questions
- **Presentation**: title_slide, agenda, problem_statement, methodology, results, comparison, future_work, conclusion, speaker_notes

## Prompt strategy

System prompts (`app/reports/prompts.py`) enforce:

1. Synthesis only from provided knowledge + evidence chunks
2. Inline `[Doc: Title]` markers for claims
3. Explicit disagreement when sources conflict
4. Writing-style guidance per mode
5. Exact `section_id` list per report type

User prompt includes project name, document list, structured knowledge, retrieved excerpts, and optional custom instructions.

## Citation strategy

1. LLM cites document **titles** in `cited_documents` and inline markers
2. Quality pass removes titles not in scope
3. `build_reference_list()` formats bibliography in selected style (IEEE/APA/MLA/Chicago)
4. Inline `[Doc: Title]` → numeric `[1]` keys in section content

References are derived from project documents only (title + optional knowledge `references` field for year hints).

## Export implementation

`app/reports/export.py`:

- **Markdown / HTML / JSON**: string serializers from merged content + edits
- **DOCX**: `python-docx`
- **PDF**: `pymupdf` (fitz) text layout

Exports use edited content when present (preview = export).

## Frontend

Route: `/projects/:id/reports` — **AI Report Generator**

Features:

- Report type, citation style, writing style selectors
- Entire project or selected documents
- Generate, preview, section-level edit with **autosave** (900ms debounce)
- Regenerate (new version)
- Export PDF, DOCX, Markdown, HTML, JSON
- Saved reports sidebar

Linked from project detail header: **AI Reports**.

## Testing

```bash
cd backend
.venv\Scripts\python -m pytest tests/test_reports.py -v
```

Verified:

- Literature review generation with 12+ sections and references
- Autosave patch endpoint
- All export formats return content
- Regenerate creates version 2
- Comparison report includes methodology_table section

Uses `FakeLLMProvider` structured `GeneratedReportLLM` responses and real document processing pipeline.

## File map

| Area | Path |
|------|------|
| Types & section lists | `backend/app/reports/types.py` |
| Prompts | `backend/app/reports/prompts.py` |
| LLM schema | `backend/app/reports/llm_schemas.py` |
| Citations | `backend/app/reports/citations.py` |
| Quality | `backend/app/reports/quality.py` |
| Export | `backend/app/reports/export.py` |
| Service | `backend/app/services/report_service.py` |
| API | `backend/app/api/v1/endpoints/reports.py` |
| Models | `backend/app/models/research_report.py` |
| Migration | `backend/alembic/versions/010_research_reports.py` |
| Frontend | `frontend/src/features/reports/` |

## Migration

```bash
cd backend
.venv\Scripts\python -m alembic upgrade head
```

## Limitations & future work

- PDF export uses simple text layout (not full academic typesetting)
- Bibliography uses document titles when full metadata (authors, DOI) is unavailable
- Presentation output is structured content (PowerPoint file generation is a future export step)
- Citation verification is title-based; chunk-level inline citations can be extended in a later phase
