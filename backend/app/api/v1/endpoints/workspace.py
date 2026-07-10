from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.workspace import (
    ActivityLogRead,
    BookmarkCreate,
    BookmarkRead,
    FavoriteCreate,
    FavoriteRead,
    GlobalSearchResponse,
    ProjectDashboardSummary,
    ReadingStatusRead,
    ReadingStatusUpdate,
    TagAssignmentCreate,
    TagAssignmentRead,
    TagCreate,
    TagRead,
    WorkspaceNoteCreate,
    WorkspaceNoteRead,
    WorkspaceNoteUpdate,
)
from app.services.workspace_service import workspace_service

router = APIRouter(tags=["workspace"])


@router.get("/projects/{project_id}/dashboard", response_model=ProjectDashboardSummary)
def get_project_dashboard(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectDashboardSummary:
    return workspace_service.get_project_dashboard(db, current_user, project_id)


@router.get("/workspace/notes", response_model=list[WorkspaceNoteRead])
def list_notes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
    document_id: UUID | None = Query(default=None),
    chat_message_id: UUID | None = Query(default=None),
) -> list[WorkspaceNoteRead]:
    return [
        WorkspaceNoteRead.model_validate(note)
        for note in workspace_service.list_notes(
            db,
            current_user,
            project_id=project_id,
            document_id=document_id,
            chat_message_id=chat_message_id,
        )
    ]


@router.post("/workspace/notes", response_model=WorkspaceNoteRead, status_code=201)
def create_note(
    payload: WorkspaceNoteCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceNoteRead:
    return WorkspaceNoteRead.model_validate(workspace_service.create_note(db, current_user, payload))


@router.patch("/workspace/notes/{note_id}", response_model=WorkspaceNoteRead)
def update_note(
    note_id: UUID,
    payload: WorkspaceNoteUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceNoteRead:
    return WorkspaceNoteRead.model_validate(workspace_service.update_note(db, current_user, note_id, payload))


@router.delete("/workspace/notes/{note_id}", status_code=204)
def delete_note(
    note_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    workspace_service.delete_note(db, current_user, note_id)


@router.get("/workspace/bookmarks", response_model=list[BookmarkRead])
def list_bookmarks(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
) -> list[BookmarkRead]:
    return [
        BookmarkRead.model_validate(bookmark)
        for bookmark in workspace_service.list_bookmarks(db, current_user, project_id=project_id)
    ]


@router.post("/workspace/bookmarks", response_model=BookmarkRead, status_code=201)
def create_bookmark(
    payload: BookmarkCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BookmarkRead:
    return BookmarkRead.model_validate(workspace_service.create_bookmark(db, current_user, payload))


@router.delete("/workspace/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark(
    bookmark_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    workspace_service.delete_bookmark(db, current_user, bookmark_id)


@router.get("/workspace/favorites", response_model=list[FavoriteRead])
def list_favorites(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[FavoriteRead]:
    return [FavoriteRead.model_validate(item) for item in workspace_service.list_favorites(db, current_user)]


@router.post("/workspace/favorites", response_model=FavoriteRead, status_code=201)
def create_favorite(
    payload: FavoriteCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> FavoriteRead:
    return FavoriteRead.model_validate(workspace_service.create_favorite(db, current_user, payload))


@router.delete("/workspace/favorites/{favorite_id}", status_code=204)
def delete_favorite(
    favorite_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    workspace_service.delete_favorite(db, current_user, favorite_id)


@router.get("/workspace/tags", response_model=list[TagRead])
def list_tags(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    query: str | None = Query(default=None),
) -> list[TagRead]:
    return [TagRead.model_validate(tag) for tag in workspace_service.list_tags(db, current_user, query=query)]


@router.post("/workspace/tags", response_model=TagRead, status_code=201)
def create_tag(
    payload: TagCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TagRead:
    return TagRead.model_validate(workspace_service.create_tag(db, current_user, payload))


@router.get("/workspace/tag-assignments", response_model=list[TagAssignmentRead])
def list_tag_assignments(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
    document_id: UUID | None = Query(default=None),
    note_id: UUID | None = Query(default=None),
    bookmark_id: UUID | None = Query(default=None),
) -> list[TagAssignmentRead]:
    return [
        TagAssignmentRead.model_validate(item)
        for item in workspace_service.list_tag_assignments(
            db,
            current_user,
            project_id=project_id,
            document_id=document_id,
            note_id=note_id,
            bookmark_id=bookmark_id,
        )
    ]


@router.post("/workspace/tag-assignments", response_model=TagAssignmentRead, status_code=201)
def assign_tag(
    payload: TagAssignmentCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TagAssignmentRead:
    return TagAssignmentRead.model_validate(workspace_service.assign_tag(db, current_user, payload))


@router.delete("/workspace/tag-assignments/{assignment_id}", status_code=204)
def delete_tag_assignment(
    assignment_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    workspace_service.delete_tag_assignment(db, current_user, assignment_id)


@router.get("/documents/{document_id}/reading-status", response_model=ReadingStatusRead)
def get_reading_status(
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ReadingStatusRead:
    return ReadingStatusRead.model_validate(workspace_service.get_reading_status(db, current_user, document_id))


@router.patch("/documents/{document_id}/reading-status", response_model=ReadingStatusRead)
def update_reading_status(
    document_id: UUID,
    payload: ReadingStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ReadingStatusRead:
    return ReadingStatusRead.model_validate(
        workspace_service.update_reading_status(db, current_user, document_id, payload)
    )


@router.get("/projects/{project_id}/activity", response_model=list[ActivityLogRead])
def list_project_activity(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(default=20, ge=1, le=100),
) -> list[ActivityLogRead]:
    return [
        ActivityLogRead.model_validate(item)
        for item in workspace_service.list_activity(db, current_user, project_id=project_id, limit=limit)
    ]


@router.get("/workspace/search", response_model=GlobalSearchResponse)
def global_search(
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=50, ge=1, le=100),
    db: Annotated[Session, Depends(get_db)] = None,
    current_user: Annotated[User, Depends(get_current_user)] = None,
) -> GlobalSearchResponse:
    return workspace_service.global_search(db, current_user, q, limit=limit)


@router.get("/projects/{project_id}/export/notes")
def export_notes(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return workspace_service.export_notes(db, current_user, project_id)


@router.get("/workspace/export/bookmarks")
def export_bookmarks(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return JSONResponse(workspace_service.export_bookmarks(db, current_user))


@router.get("/projects/{project_id}/export/metadata")
def export_project_metadata(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return JSONResponse(workspace_service.export_project_metadata(db, current_user, project_id))
