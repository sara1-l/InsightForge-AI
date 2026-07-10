from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.research_agent import (
    AgentSessionDetailRead,
    AgentSessionListResponse,
    AgentSessionRead,
    StartAgentRequest,
)
from app.services.agent_service import agent_service

router = APIRouter(tags=["agent"])


@router.post("/projects/{project_id}/agent/runs", response_model=AgentSessionDetailRead)
def start_agent_run(
    project_id: UUID,
    payload: StartAgentRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentSessionDetailRead:
    return agent_service.start_run(db, current_user, project_id, payload)


@router.get("/projects/{project_id}/agent/runs", response_model=AgentSessionListResponse)
def list_agent_runs(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentSessionListResponse:
    return agent_service.list_sessions(db, current_user, project_id)


@router.get("/agent/runs/{session_id}", response_model=AgentSessionDetailRead)
def get_agent_run(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentSessionDetailRead:
    return agent_service.get_session(db, current_user, session_id)


@router.post("/agent/runs/{session_id}/clear-memory", response_model=AgentSessionRead)
def clear_agent_memory(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AgentSessionRead:
    return agent_service.clear_memory(db, current_user, session_id)
