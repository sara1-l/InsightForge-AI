# Phase 12D: AI Debug Mode, Pipeline Visualization & Observability

Phase 12D adds a developer-only observability layer on top of the existing AI trace infrastructure from Phases 12A–12C. Normal users are unaffected unless Developer Mode is enabled in Settings.

## Architecture

### Data capture

- `AIResponseTrace.debug_metadata` (JSONB) stores per-interaction pipeline stages, timeline events, sanitized prompt previews, and performance segments.
- `chat_service` captures pipeline timing during chat without changing retrieval, embeddings, or answer generation behavior.
- `AgentOrchestrator` records per-tool `duration_ms` in `AgentStep.output_data`.
- `debug_service` assembles read models from traces, agent steps, and document processing logs.

### Backend services

- `backend/app/services/debug_service.py` — trace debug assembly, agent run debug, project overview, error aggregation, exports.
- `backend/app/services/trace_service.py` — extended to persist optional `debug_metadata`.
- `backend/app/services/chat_service.py` — builds sanitized debug metadata after each chat response.

### API endpoints

- `GET /api/v1/debug/traces/{trace_id}`
- `GET /api/v1/debug/messages/{message_id}`
- `GET /api/v1/debug/agent/runs/{session_id}`
- `GET /api/v1/debug/projects/{project_id}/overview`
- `GET /api/v1/debug/projects/{project_id}/sessions`
- `GET /api/v1/debug/projects/{project_id}/errors`
- `GET /api/v1/debug/traces/{trace_id}/export?format=json|csv|pdf`

### Frontend

- `DeveloperModeProvider` — localStorage-backed developer settings (disabled by default).
- `SettingsPage` — Developer Mode toggles for debug visibility options.
- `AIDebugConsolePage` — tabbed debug console at `projects/:id/debug-console` with:
  - Pipeline visualization
  - Performance profiler
  - Retrieval inspector + prompt inspector
  - Session timeline
  - Error console
  - Model observability metrics
  - JSON / CSV / PDF export

## Security

Developer Mode only exposes explainable metadata:

- Sanitized prompt summaries (truncated previews)
- Retrieval chunks and timings
- Model/provider/token/cost metadata already stored on traces

It does **not** expose API keys, hidden chain-of-thought, or full private prompts.

## Migration

- `backend/alembic/versions/013_ai_debug_metadata.py` adds `debug_metadata` to `ai_response_traces`.

## Testing

- `backend/tests/test_debug.py` covers trace debug payloads, project overview, sessions, errors, and exports.

Run:

```bash
backend\.venv\Scripts\python.exe -m pytest backend/tests/test_debug.py backend/tests/test_traces.py
npm run build
```

## Unchanged behavior

No changes were made to:

- RAG answer generation logic
- Retrieval quality or ranking
- Embedding generation
- Report generation
- Discovery workflows

Phase 12D is read-only observability plus metadata capture on existing successful chat/agent flows.
