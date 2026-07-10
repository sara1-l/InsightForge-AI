# Phase 1 Verification Bug Report

## Scope Verified

1. Authentication flow
2. JWT storage
3. Refresh token flow
4. Project CRUD
5. Document CRUD
6. Ownership checks
7. Database migrations
8. Upload reliability
9. Error handling
10. Frontend API integration

## Verification Summary

- Backend live health check passed on `http://127.0.0.1:8000/health`
- Backend test suite passed: `15 passed`
- Frontend production build passed: `npm run build`
- Manual auth lifecycle checks passed:
  - register
  - login
  - `/auth/me`
  - refresh
  - logout
  - refresh after logout
- Validation error handling passed with expected `422` response shape
- Alembic migration was re-applied successfully on a fresh scratch database before schema inspection

## Bugs Found

### 1. Invalid refresh tokens returned `404` instead of `401`

Severity: High

Problem:
- `POST /api/v1/auth/refresh` returned `404` for malformed or invalid refresh tokens.
- This was semantically incorrect and made auth failures look like missing resources instead of failed authentication.

Fix:
- Added a dedicated `unauthorized()` exception helper.
- Updated refresh-token validation to return `401 Unauthorized`.

Files:
- `backend/app/core/exceptions.py`
- `backend/app/api/v1/endpoints/auth.py`

### 2. Frontend could remain in a stale authenticated state after refresh failure

Severity: High

Problem:
- If an access token expired and refresh also failed, the shared API client cleared the in-memory token but the React auth state still kept the user object.
- Protected screens could continue rendering while every API request failed.

Fix:
- Added a shared auth-failure notification path in the API client.
- `AuthProvider` now listens for auth failure and clears the current user immediately.

Files:
- `frontend/src/lib/api-client.ts`
- `frontend/src/features/auth/AuthProvider.tsx`

### 3. Document download bypassed the shared refresh-token flow

Severity: Medium

Problem:
- Document download used `fetch()` directly instead of the shared Axios client.
- Expired access tokens could cause downloads to fail even when refresh cookies were still valid.

Fix:
- Moved document download into the shared API client with `responseType: "blob"`.
- Download now benefits from the same refresh/retry behavior as the rest of the app.

Files:
- `frontend/src/features/documents/api.ts`
- `frontend/src/features/projects/pages/ProjectDetailPage.tsx`

### 4. Document upload could orphan files if database commit failed

Severity: Medium

Problem:
- Files were written to local storage before the document row was committed.
- If `db.commit()` failed, the file remained on disk with no matching DB record.

Fix:
- Wrapped document persistence in `try/except`.
- Added `db.rollback()` and file cleanup on commit failure.

Files:
- `backend/app/services/document_service.py`

### 5. Missing document files could surface as server errors during download

Severity: Medium

Problem:
- If a file was missing on disk but the document row still existed, `FileNotFoundError` would bubble out of storage access.

Fix:
- Translated missing storage files into a clean `404` response.

Files:
- `backend/app/services/document_service.py`

### 6. Test suite was not reliably repeatable across runs

Severity: Medium

Problem:
- Tests used fixed emails and persistent database state.
- Re-running the suite against the same database could eventually cause false failures.

Fix:
- Added automatic database cleanup between tests.
- Added explicit auth refresh/logout tests.
- Removed the duplicate pytest configuration warning source from `pyproject.toml`.

Files:
- `backend/tests/conftest.py`
- `backend/tests/test_auth.py`
- `backend/pyproject.toml`

### 7. Setup documentation used shell-copy commands that were not portable to this environment

Severity: Low

Problem:
- The setup guide used `cp` even though the environment is Windows/PowerShell-first.

Fix:
- Reworded the steps to say “Copy ... to ...” instead of prescribing `cp`.

Files:
- `README.md`

## Final Status

Phase 1 is in good shape for Phase 2.

Validated:
- Auth flow
- JWT access token in memory
- Refresh token in httpOnly cookie
- Project CRUD
- Document CRUD
- Ownership checks
- Upload validation
- Error handling
- Frontend API integration
- Migrations against the live database

## Remaining Notes

- Backend tests still emit a third-party Starlette deprecation warning from `fastapi.testclient`. This does not block Phase 2.
- A scratch verification database named `if_verify_7bf3bd7b` was created during migration verification and was not dropped automatically because destructive database deletion requires explicit approval in this environment.
