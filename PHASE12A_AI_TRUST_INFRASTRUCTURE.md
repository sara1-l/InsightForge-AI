# Phase 12A: AI Trust Infrastructure

This phase adds backend-only trust tracing for AI-generated responses without changing user-visible behavior, retrieval quality, or answer generation logic.

## Added

- `AIResponseTrace` and `AIRetrievalChunk` SQLAlchemy models.
- Alembic migration `012_ai_trust_traces`.
- `TraceService` for reusable trace persistence and lookup.
- LLM response metadata support for provider, model, tokens, latency, and optional cost.
- Automatic trace creation after successful chat responses.
- Retrieval metadata enrichment for chunk page number, chunk length, highlighted passage, and metadata payloads.
- New backend endpoints:
  - `GET /api/v1/traces/{trace_id}`
  - `GET /api/v1/chat/messages/{id}/trace`
- Backend tests covering trace creation and retrieval.

## Notes

- Existing chat behavior is unchanged; tracing runs after response generation and only persists metadata.
- Token and cost values remain `null` when a provider does not return them.
- The infrastructure is reusable for future agent, report, and discovery tracing work.
