# Phase 7 — Research Discovery Platform

InsightForge AI now discovers high-quality resources from the internet and imports them into research projects with automatic processing and RAG indexing.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Research Discovery UI                        │
│  /discovery  ·  /projects/:id/discovery                         │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API
┌────────────────────────────▼────────────────────────────────────┐
│              discovery_service  ·  discovery_import_service        │
│   orchestration · dedupe · filters · LLM briefing · import       │
└────────────┬───────────────────────────────┬────────────────────┘
             │                               │
┌────────────▼────────────┐    ┌─────────────▼──────────────────┐
│   Provider Registry      │    │  Document pipeline (existing)   │
│   DiscoveryProvider      │    │  storage → OCR → chunks → RAG   │
│   protocol + adapters    │    └─────────────────────────────────┘
└────────────┬────────────┘
             │
   arXiv · Semantic Scholar · Crossref · PubMed · CORE
   GitHub · Hugging Face · Government · News (optional)
```

### Design decisions

| Decision | Rationale |
|----------|-----------|
| **Provider protocol** (`DiscoveryProvider`) | New sources are added by implementing `search()` + `fetch_pdf()` and registering the class in `registry.py` — no changes to orchestration code. |
| **Registry, not hardcoded calls** | `discovery_service` only talks to `get_provider_registry()`; source list is data-driven. |
| **Parallel async search** | `asyncio.gather` queries all enabled providers concurrently for low latency. |
| **Trust scores per provider** | Heuristic scores (e.g. PubMed 0.93, news 0.65) surface source quality without a separate ML model. |
| **Title deduplication** | Normalized title matching reduces duplicate papers across Crossref / Semantic Scholar / arXiv. |
| **Text fallback on import** | When PDF download fails, abstract/metadata is saved as `.txt` so processing and RAG still work. |
| **Reuse document pipeline** | Imports call existing `run_document_processing()` — embeddings, knowledge extraction, and chat work immediately. |
| **Optional API keys** | CORE and NewsAPI disable themselves when keys are missing; free APIs work out of the box. |

## Provider system

Location: `backend/app/discovery/`

| Provider | API | Auth | Document types |
|----------|-----|------|----------------|
| arXiv | export.arxiv.org | None | Research papers |
| Semantic Scholar | api.semanticscholar.org | Optional key | Research papers |
| Crossref | api.crossref.org | None (polite UA) | Papers, reports |
| PubMed | E-utilities | None | Medical papers |
| CORE | api.core.ac.uk | API key required | Open-access papers |
| GitHub | api.github.com | Optional token | Technical docs |
| Hugging Face | huggingface.co/api/datasets | None | Datasets |
| Government | NASA Images + World Bank Catalog | None | Government reports |
| News | newsapi.org | API key required | News |

### Adding a new provider

1. Create `backend/app/discovery/providers/my_source.py` implementing `DiscoveryProvider`.
2. Add the class to `_PROVIDER_CLASSES` in `registry.py`.
3. Add enum values to `DiscoverySourceType` / `DiscoveryDocumentType` if needed.
4. Optionally add config keys in `config.py`.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/discovery/providers` | List enabled providers |
| POST | `/api/v1/discovery/search` | Multi-source search + AI briefing |
| GET | `/api/v1/discovery/history` | Recent, favorites, imports |
| GET | `/api/v1/discovery/searches/{id}` | Reload a past search |
| PATCH | `/api/v1/discovery/searches/{id}/favorite` | Toggle favorite |
| POST | `/api/v1/discovery/import` | Import selected results to project |

### Search request

```json
{
  "topic": "AI in Healthcare",
  "document_types": ["research_paper"],
  "sort_by": "citations",
  "max_results": 40
}
```

### Import request

```json
{
  "project_id": "uuid",
  "search_id": "uuid",
  "items": [{ "external_id": "arxiv:2401.12345" }]
}
```

## Database (migration `008_discovery`)

- **`discovery_searches`** — topic, filters, results snapshot, LLM overview, related topics, favorite flag
- **`discovery_imports`** — links external results → documents with status tracking

## Frontend

- **Routes:** `/discovery`, `/projects/:id/discovery`
- **Features:** topic search, type filters, sort, result cards with trust scores, preview dialog, multi-select import, AI assistant tab, history tab
- **Navigation:** header link + project hub button

## Configuration (optional)

Add to `backend/.env`:

```env
SEMANTIC_SCHOLAR_API_KEY=
CORE_API_KEY=
GITHUB_API_TOKEN=
NEWS_API_KEY=
```

## Testing

```bash
cd backend
pytest tests/test_discovery.py -v
```

Tests cover:
- Provider listing
- Search with mocked providers
- Document type filtering
- Import → processing → semantic search (RAG)

## Future scalability

- **RSS / OECD / WHO / IEEE** — add providers implementing the same protocol
- **Kaggle / UCI** — dataset providers with API keys
- **RFC provider** — fetch IETF RFC index
- **Rate limiting** — per-provider token buckets in `discovery_service`
- **Caching** — Redis cache for search results by topic hash
- **Webhook notifications** — notify when background import processing completes
- **Scheduled discovery** — cron re-runs favorite topics and suggests new papers

## Files added / changed

### Backend
- `app/discovery/` — provider system
- `app/models/discovery.py`
- `app/schemas/discovery.py`
- `app/services/discovery_service.py`
- `app/services/discovery_import_service.py`
- `app/api/v1/endpoints/discovery.py`
- `alembic/versions/008_discovery.py`

### Frontend
- `src/features/discovery/`
- `src/types/discovery.ts`
- Router + header + project hub links

### Tests
- `tests/test_discovery.py`
- `tests/fake_discovery.py`
