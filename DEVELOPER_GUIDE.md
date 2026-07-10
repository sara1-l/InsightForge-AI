# Developer Guide

## Local Development

1. Start PostgreSQL:
   - `docker compose up -d db`
2. Backend:
   - create virtualenv
   - `pip install -r backend/requirements.txt`
   - `alembic upgrade head`
   - `uvicorn app.main:app --reload --port 8000`
3. Frontend:
   - `npm install` in `frontend`
   - `npm run dev`

## Frontend Conventions

- App shell lives in `frontend/src/components/layout`
- Feature routes live under `frontend/src/features`
- Shared visual primitives live under `frontend/src/components/ui`
- Theme preferences are handled in `frontend/src/features/settings/ThemeProvider.tsx`

## Backend Conventions

- API endpoints: `backend/app/api/v1/endpoints`
- business logic: `backend/app/services`
- shared config/security: `backend/app/core`

## CI

GitHub Actions runs:
- frontend build
- backend migrations
- backend tests

## Deployment

- `backend/Dockerfile` builds the FastAPI service
- `frontend/Dockerfile` builds and serves the SPA
- `docker-compose.yml` brings up database, backend, and frontend
