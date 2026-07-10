from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.research_project import (
    ResearchProjectCreate,
    ResearchProjectList,
    ResearchProjectRead,
    ResearchProjectUpdate,
)
from app.services.project_service import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=ResearchProjectList)
def list_projects(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> ResearchProjectList:
    items, total = project_service.list_projects(db, current_user, skip, limit)
    return ResearchProjectList(
        items=[ResearchProjectRead.model_validate(p) for p in items],
        total=total,
    )


@router.post("", response_model=ResearchProjectRead, status_code=201)
def create_project(
    data: ResearchProjectCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchProjectRead:
    project = project_service.create_project(db, current_user, data)
    return ResearchProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ResearchProjectRead)
def get_project(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchProjectRead:
    project = project_service.get_project(db, current_user, project_id)
    return ResearchProjectRead.model_validate(project)


@router.patch("/{project_id}", response_model=ResearchProjectRead)
def update_project(
    project_id: UUID,
    data: ResearchProjectUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchProjectRead:
    project = project_service.update_project(db, current_user, project_id, data)
    return ResearchProjectRead.model_validate(project)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    project_service.delete_project(db, current_user, project_id)
