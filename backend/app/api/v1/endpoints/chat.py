from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionSummary,
    DocumentChatRequest,
)
from app.services.chat_service import chat_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ChatResponse:
    if payload.project_id is None:
        from app.core.exceptions import bad_request

        raise bad_request("project_id is required")
    result = chat_service.chat(
        db,
        current_user,
        payload.message,
        project_id=payload.project_id,
        session_id=payload.session_id,
        action=payload.action,
    )
    return ChatResponse.model_validate(result)


@router.post("/project/{project_id}", response_model=ChatResponse)
def chat_with_project(
    project_id: UUID,
    payload: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ChatResponse:
    result = chat_service.chat(
        db,
        current_user,
        payload.message,
        project_id=project_id,
        session_id=payload.session_id,
        action=payload.action,
    )
    return ChatResponse.model_validate(result)


@router.post("/document/{document_id}", response_model=ChatResponse)
def chat_with_document(
    document_id: UUID,
    payload: DocumentChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ChatResponse:
    result = chat_service.chat(
        db,
        current_user,
        payload.message,
        project_id=payload.project_id,
        document_id=document_id,
        session_id=payload.session_id,
        action=payload.action,
    )
    return ChatResponse.model_validate(result)


@router.get("/history", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: Annotated[UUID, Query()],
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ChatHistoryResponse:
    history = chat_service.get_history(db, current_user, session_id)
    return ChatHistoryResponse.model_validate(history)


@router.get("/sessions", response_model=list[ChatSessionSummary])
def list_chat_sessions(
    project_id: Annotated[UUID, Query()],
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    document_id: Annotated[UUID | None, Query()] = None,
) -> list[ChatSessionSummary]:
    sessions = chat_service.list_sessions(db, current_user, project_id, document_id)
    return [ChatSessionSummary.model_validate(item) for item in sessions]
