from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.debug import (
    AgentRunDebugRead,
    DebugErrorRead,
    DebugSessionSummaryRead,
    ProjectDebugOverviewRead,
    TraceDebugRead,
)
from app.services.debug_service import debug_service
from app.services.project_service import project_service

router = APIRouter(prefix="/debug", tags=["debug"])


@router.get("/traces/{trace_id}", response_model=TraceDebugRead)
def get_trace_debug(
    trace_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TraceDebugRead:
    return debug_service.get_trace_debug(db, current_user, trace_id)


@router.get("/messages/{message_id}", response_model=TraceDebugRead)
def get_message_debug(
    message_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TraceDebugRead:
    return debug_service.get_message_debug(db, current_user, message_id)


@router.get("/agent/runs/{session_id}", response_model=AgentRunDebugRead)
def get_agent_run_debug(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentRunDebugRead:
    return debug_service.get_agent_run_debug(db, current_user, session_id)


@router.get("/projects/{project_id}/overview", response_model=ProjectDebugOverviewRead)
def get_project_debug_overview(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectDebugOverviewRead:
    return debug_service.get_project_overview(db, current_user, project_id)


@router.get("/projects/{project_id}/sessions", response_model=list[DebugSessionSummaryRead])
def list_project_debug_sessions(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(default=25, ge=1, le=100),
) -> list[DebugSessionSummaryRead]:
    return debug_service.list_project_sessions(db, current_user, project_id, limit=limit)


@router.get("/projects/{project_id}/errors", response_model=list[DebugErrorRead])
def list_project_debug_errors(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(default=50, ge=1, le=200),
) -> list[DebugErrorRead]:
    return debug_service.list_project_errors(db, current_user, project_id, limit=limit)


@router.get("/traces/{trace_id}/export")
def export_trace_debug(
    trace_id: UUID,
    export_format: str = Query(default="json", alias="format"),
    db: Annotated[Session, Depends(get_db)] = None,
    current_user: Annotated[User, Depends(get_current_user)] = None,
):
    return debug_service.export_trace_debug(db, current_user, trace_id, export_format)
