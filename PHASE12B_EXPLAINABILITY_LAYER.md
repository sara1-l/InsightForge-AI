# Phase 12B: Explainability Layer & Trust UI

Phase 12B exposes the trust-trace data added in Phase 12A without changing the AI pipeline, retrieval logic, embeddings, or semantic search.

## Added

- Collapsible `AI Trust Panel` below assistant chat responses.
- Reusable trust UI components:
  - confidence meter
  - evidence strength badge
  - hallucination warning
  - answer footer
  - source inspector
  - source drawer
- Clickable citations that open source inspection details.
- Project-level `AI Explainability` page with:
  - latest traces
  - confidence history
  - evidence quality summary
  - recent AI responses
  - most cited documents
- Document trust badges on project and document detail surfaces.

## Backend read APIs

- Existing:
  - `GET /api/v1/traces/{trace_id}`
  - `GET /api/v1/chat/messages/{id}/trace`
- Added for Phase 12B:
  - `GET /api/v1/projects/{project_id}/traces`
  - `GET /api/v1/projects/{project_id}/traces/overview`

## Notes

- All trust and explainability UI reads existing stored trace data.
- No answer generation behavior was changed.
- No retrieval ranking, embedding, or semantic search logic was modified.
- Document trust badges are derived from existing document/indexing/extraction fields.
