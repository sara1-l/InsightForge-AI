# InsightForge AI Architecture

## Overview

InsightForge AI is a research workflow platform composed of a React SPA, a FastAPI backend, PostgreSQL with `pgvector`, and local document storage.

```mermaid
flowchart LR
    user[User Browser] --> frontend[React + Vite SPA]
    frontend --> api[FastAPI API]
    api --> db[(PostgreSQL + pgvector)]
    api --> storage[(Local Document Storage)]
    api --> llm[LLM Providers]
    api --> processing[OCR / Extraction / Indexing]
    processing --> db
    processing --> storage
```

## Main Subsystems

- Frontend:
  - authenticated app shell
  - research discovery
  - project dashboards
  - document workspaces
  - report generation
  - autonomous research agent
  - workspace utilities, settings, and profile

- Backend:
  - auth and token refresh
  - project/document CRUD
  - document processing pipeline
  - retrieval and chat orchestration
  - research intelligence and reporting
  - agent orchestration

## Production Readiness Additions

- dark/light theme support
- shell-level navigation and command-entry UX
- offline awareness and stronger recovery surfaces
- query caching defaults in the SPA
- environment-aware secure refresh cookies
- lightweight per-IP auth/upload rate limiting
- stricter upload extension and filename validation
- Dockerfiles and GitHub Actions CI
