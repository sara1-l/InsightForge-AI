from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.chat import ChatAction


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: UUID | None = None
    project_id: UUID | None = None
    action: ChatAction = ChatAction.chat


class DocumentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: UUID | None = None
    project_id: UUID
    action: ChatAction = ChatAction.chat


class CitationRead(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    similarity_score: float


class ChatMessageRead(BaseModel):
    id: UUID
    role: str
    content: str
    action: str
    confidence: str | None
    low_confidence: bool
    citations: list[Any]
    created_at: datetime


class ChatResponse(BaseModel):
    session_id: UUID
    message: ChatMessageRead
    user_message_id: UUID


class ChatSessionSummary(BaseModel):
    session_id: UUID
    title: str
    scope: str
    document_id: UUID | None
    updated_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: UUID
    project_id: UUID
    document_id: UUID | None
    scope: str
    title: str
    messages: list[ChatMessageRead]
