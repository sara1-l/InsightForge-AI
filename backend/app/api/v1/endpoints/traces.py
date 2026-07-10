from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.traces import AIResponseTraceRead, ExplainabilityOverviewRead
from app.services.project_service import project_service
from app.services.trace_service import trace_service

router = APIRouter(tags=["traces"])


@router.get("/traces/{trace_id}", response_model=AIResponseTraceRead)
def get_trace(
    trace_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AIResponseTraceRead:
    trace = trace_service.get_trace(db, current_user, trace_id)
    return trace_service.to_trace_read(trace)


@router.get("/chat/messages/{message_id}/trace", response_model=AIResponseTraceRead)
def get_chat_message_trace(
    message_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AIResponseTraceRead:
    trace = trace_service.get_trace_for_chat_message(db, current_user, message_id)
    return trace_service.to_trace_read(trace)


@router.get("/projects/{project_id}/traces", response_model=list[AIResponseTraceRead])
def list_project_traces(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[AIResponseTraceRead]:
    project_service.get_project(db, current_user, project_id)
    traces = trace_service.list_project_traces(db, current_user, project_id, limit=limit)
    return [trace_service.to_trace_read(trace) for trace in traces]


@router.get(
    "/projects/{project_id}/traces/overview",
    response_model=ExplainabilityOverviewRead,
)
def get_project_trace_overview(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ExplainabilityOverviewRead:
    project_service.get_project(db, current_user, project_id)
    return trace_service.get_project_explainability_overview(db, current_user, project_id)
