from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverviewRead,
    DocumentAnalyticsResponseRead,
    ModelAnalyticsRead,
    ProjectAnalyticsRead,
    TimelineAnalyticsRead,
    UserAnalyticsRead,
)
from app.services.analytics_service import analytics_service
from app.services.project_service import project_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewRead)
def get_analytics_overview(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
) -> AnalyticsOverviewRead:
    if project_id is not None:
        project_service.get_project(db, current_user, project_id)
    return analytics_service.get_overview(db, current_user, project_id)


@router.get("/project/{project_id}", response_model=ProjectAnalyticsRead)
def get_project_analytics(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectAnalyticsRead:
    return analytics_service.get_project_analytics(db, current_user, project_id)


@router.get("/document/{project_id}", response_model=DocumentAnalyticsResponseRead)
def get_document_analytics(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentAnalyticsResponseRead:
    return analytics_service.get_document_analytics(db, current_user, project_id)


@router.get("/user", response_model=UserAnalyticsRead)
def get_user_analytics(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
) -> UserAnalyticsRead:
    if project_id is not None:
        project_service.get_project(db, current_user, project_id)
    return analytics_service.get_user_analytics(db, current_user, project_id)


@router.get("/model", response_model=ModelAnalyticsRead)
def get_model_analytics(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
) -> ModelAnalyticsRead:
    if project_id is not None:
        project_service.get_project(db, current_user, project_id)
    return analytics_service.get_model_analytics(db, current_user, project_id)


@router.get("/timeline", response_model=TimelineAnalyticsRead)
def get_timeline_analytics(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=10, le=500),
) -> TimelineAnalyticsRead:
    if project_id is not None:
        project_service.get_project(db, current_user, project_id)
    return analytics_service.get_timeline(db, current_user, project_id, limit=limit)


@router.get("/project/{project_id}/export")
def export_project_analytics(
    project_id: UUID,
    export_format: str = Query(default="json", alias="format"),
    db: Annotated[Session, Depends(get_db)] = None,
    current_user: Annotated[User, Depends(get_current_user)] = None,
):
    project_service.get_project(db, current_user, project_id)
    return analytics_service.export_project_analytics(
        db, current_user, project_id, export_format
    )
