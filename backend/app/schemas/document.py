from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import DocumentStatus
from app.models.document_processing_log import ProcessingEventType


class DocumentTrustBadgeRead(BaseModel):
    id: str
    label: str
    tone: str
    detail: str | None = None


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    user_id: UUID
    title: str
    original_filename: str
    mime_type: str
    file_size: int
    storage_path: str
    status: DocumentStatus
    error_message: str | None = None
    metadata: dict[str, Any] = Field(validation_alias="metadata_")
    trust_badges: list[DocumentTrustBadgeRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DocumentList(BaseModel):
    items: list[DocumentRead]
    total: int


class DocumentTextRead(BaseModel):
    document_id: UUID
    text: str
    status: DocumentStatus
    extraction_method: str | None = None


class DocumentTablesRead(BaseModel):
    document_id: UUID
    tables: list[dict[str, Any]]
    table_count: int


class DocumentMetadataRead(BaseModel):
    document_id: UUID
    metadata: dict[str, Any]


class ProcessingStatusRead(BaseModel):
    document_id: UUID
    status: DocumentStatus
    error_message: str | None = None
    is_complete: bool
    has_text: bool
    has_tables: bool


class ProcessingLogRead(BaseModel):
    id: UUID
    event_type: ProcessingEventType
    message: str | None
    details: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProcessingLogList(BaseModel):
    items: list[ProcessingLogRead]
    total: int
