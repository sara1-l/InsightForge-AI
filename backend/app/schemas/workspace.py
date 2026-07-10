from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.workspace import (
    ActivityType,
    BookmarkTargetType,
    FavoriteTargetType,
    NoteFormat,
    NoteSourceType,
    ReadingState,
    TagTargetType,
)


class WorkspaceNoteCreate(BaseModel):
    project_id: UUID | None = None
    document_id: UUID | None = None
    chat_message_id: UUID | None = None
    source_type: NoteSourceType
    title: str = Field(min_length=1, max_length=255)
    content: str = ""
    format: NoteFormat = NoteFormat.markdown


class WorkspaceNoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = None


class WorkspaceNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    document_id: UUID | None
    chat_message_id: UUID | None
    source_type: NoteSourceType
    title: str
    content: str
    format: NoteFormat
    created_at: datetime
    updated_at: datetime


class BookmarkCreate(BaseModel):
    project_id: UUID | None = None
    document_id: UUID | None = None
    target_type: BookmarkTargetType
    target_id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    summary: str | None = None
    url: str | None = None
    snapshot: dict[str, Any] = Field(default_factory=dict)


class BookmarkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    document_id: UUID | None
    target_type: BookmarkTargetType
    target_id: str
    title: str
    summary: str | None
    url: str | None
    snapshot: dict[str, Any]
    created_at: datetime


class FavoriteCreate(BaseModel):
    project_id: UUID | None = None
    document_id: UUID | None = None
    target_type: FavoriteTargetType
    target_id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)


class FavoriteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    document_id: UUID | None
    target_type: FavoriteTargetType
    target_id: str
    title: str
    created_at: datetime


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    color: str | None = None


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    color: str | None
    created_at: datetime


class TagAssignmentCreate(BaseModel):
    tag_id: UUID
    target_type: TagTargetType
    target_id: str = Field(min_length=1, max_length=255)
    project_id: UUID | None = None
    document_id: UUID | None = None
    note_id: UUID | None = None
    bookmark_id: UUID | None = None


class TagAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tag_id: UUID
    target_type: TagTargetType
    target_id: str
    project_id: UUID | None
    document_id: UUID | None
    note_id: UUID | None
    bookmark_id: UUID | None
    created_at: datetime


class ReadingStatusUpdate(BaseModel):
    status: ReadingState
    progress_percent: int = Field(default=0, ge=0, le=100)


class ReadingStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: UUID
    status: ReadingState
    progress_percent: int
    updated_at: datetime


class ActivityLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    document_id: UUID | None
    activity_type: ActivityType
    title: str
    description: str | None
    metadata: dict[str, Any] = Field(validation_alias="metadata_")
    created_at: datetime


class ProjectDashboardSummary(BaseModel):
    project_id: UUID
    total_documents: int
    ai_generated_summaries: int
    notes_count: int
    bookmarks_count: int
    tags_count: int
    imported_papers: int
    reading_completed: int
    reading_in_progress: int
    recent_activity: list[ActivityLogRead]
    top_tags: list[str]


class GlobalSearchResult(BaseModel):
    entity_type: str
    entity_id: str
    title: str
    subtitle: str | None = None
    project_id: UUID | None = None
    document_id: UUID | None = None


class GlobalSearchResponse(BaseModel):
    query: str
    results: list[GlobalSearchResult]
