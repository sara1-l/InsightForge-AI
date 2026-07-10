# Phase 12C: AI Analytics Dashboard & Project Intelligence

Phase 12C adds a dedicated analytics layer on top of the existing AI trace, retrieval, workspace, discovery, report, and agent data without changing RAG, retrieval, or discovery behavior.

## Backend

- Added `backend/app/schemas/analytics.py` with typed response models for overview, project health, document analytics, user insights, model analytics, search analytics, timeline events, and exports.
- Added `backend/app/services/analytics_service.py` to aggregate:
  - AI usage, confidence, evidence, citation coverage, latency, tokens, and cost from `AIResponseTrace`
  - document usage and citation patterns from `AIRetrievalChunk`
  - reports, discovery imports, notes, bookmarks, and agent runs for scorecards
  - project health from document status, OCR/text availability, embedding availability, metadata completeness, confidence, citation coverage, duplicates, missing summaries, and missing embeddings
  - user insights from activity logs, chat sessions, traces, and discovery queries
  - model analytics from provider/model usage, tokens, latency, and cost
  - timeline events from activity logs and AI traces
- Added analytics API endpoints in `backend/app/api/v1/endpoints/analytics.py`:
  - `GET /api/v1/analytics/overview`
  - `GET /api/v1/analytics/project/{project_id}`
  - `GET /api/v1/analytics/document/{project_id}`
  - `GET /api/v1/analytics/user`
  - `GET /api/v1/analytics/model`
  - `GET /api/v1/analytics/timeline`
  - `GET /api/v1/analytics/project/{project_id}/export?format=json|csv|pdf`
- Registered the analytics router in `backend/app/api/v1/router.py`.

## Frontend

- Added `recharts` for dashboard visualizations.
- Added `frontend/src/types/analytics.ts` for strongly typed analytics data.
- Added `frontend/src/features/analytics/api.ts` and `hooks.ts` with React Query integration.
- Added `frontend/src/features/analytics/pages/AIAnalyticsPage.tsx` with:
  - KPI cards
  - daily usage, token, confidence, latency, document, and provider charts
  - project health and recommendations
  - sortable document analytics
  - user insights
  - model analytics
  - search analytics
  - scrollable project timeline
  - CSV, JSON, and PDF export actions
- Added route `projects/:id/analytics` in `frontend/src/app/router.tsx`.
- Added an `Analytics` action pill to `frontend/src/features/projects/components/ProjectDashboard.tsx`.

## Testing

- Added `backend/tests/test_analytics.py` covering:
  - overview metrics
  - project health payloads
  - document analytics
  - model analytics
  - user insights
  - timeline
  - JSON, CSV, and PDF exports
- Verified:
  - `backend\.venv\Scripts\python.exe -m pytest backend/tests/test_analytics.py backend/tests/test_traces.py`
  - `npm run build`

## Existing Functionality

No RAG logic, retrieval logic, or discovery workflows were modified. Phase 12C is read-only analytics and export functionality built on top of the existing data sources introduced in earlier phases.
