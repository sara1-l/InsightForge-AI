# API Documentation

## Core Areas

### Auth

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

Production readiness notes:
- refresh token is stored in an HTTP-only cookie
- cookie security is environment configurable
- auth endpoints are rate limited

### Projects

- `GET /api/v1/projects`
- `POST /api/v1/projects`
- `GET /api/v1/projects/{id}`
- `PATCH /api/v1/projects/{id}`
- `DELETE /api/v1/projects/{id}`

### Documents

- `GET /api/v1/projects/{project_id}/documents`
- `POST /api/v1/projects/{project_id}/documents`
- `GET /api/v1/projects/{project_id}/documents/{id}`
- `GET /api/v1/projects/{project_id}/documents/{id}/text`
- `GET /api/v1/projects/{project_id}/documents/{id}/tables`
- `GET /api/v1/projects/{project_id}/documents/{id}/metadata`
- `GET /api/v1/projects/{project_id}/documents/{id}/processing-status`
- `GET /api/v1/projects/{project_id}/documents/{id}/logs`
- `GET /api/v1/projects/{project_id}/documents/{id}/download`
- `DELETE /api/v1/projects/{project_id}/documents/{id}`

Production readiness notes:
- upload extension and MIME restrictions are enforced
- upload size is capped by configuration
- upload requests are rate limited

### Discovery, Chat, Reports, Agent

See existing feature routes under:
- `backend/app/api/v1/endpoints/discovery.py`
- `backend/app/api/v1/endpoints/chat.py`
- `backend/app/api/v1/endpoints/reports.py`
- `backend/app/api/v1/endpoints/agent.py`

## Interactive Docs

Run the backend and open:
- `/docs`
- `/redoc`
