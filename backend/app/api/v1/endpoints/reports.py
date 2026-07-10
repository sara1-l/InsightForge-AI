from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.research_report import (
    GenerateReportRequest,
    RegenerateReportRequest,
    ReportVersionRead,
    ResearchReportListResponse,
    ResearchReportRead,
    UpdateReportContentRequest,
)
from app.services.report_service import report_service

router = APIRouter(tags=["reports"])


@router.post("/projects/{project_id}/reports/generate", response_model=ResearchReportRead)
def generate_report(
    project_id: UUID,
    payload: GenerateReportRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchReportRead:
    return report_service.generate_report(db, current_user, project_id, payload)


@router.get("/projects/{project_id}/reports", response_model=ResearchReportListResponse)
def list_project_reports(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchReportListResponse:
    return report_service.list_reports(db, current_user, project_id)


@router.get("/reports/{report_id}", response_model=ResearchReportRead)
def get_report(
    report_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchReportRead:
    return report_service.get_report(db, current_user, report_id)


@router.patch("/reports/{report_id}", response_model=ResearchReportRead)
def update_report(
    report_id: UUID,
    payload: UpdateReportContentRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchReportRead:
    return report_service.update_report_content(db, current_user, report_id, payload)


@router.post("/reports/{report_id}/regenerate", response_model=ResearchReportRead)
def regenerate_report(
    report_id: UUID,
    payload: RegenerateReportRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResearchReportRead:
    return report_service.regenerate_report(db, current_user, report_id, payload)


@router.get("/reports/{report_id}/versions", response_model=list[ReportVersionRead])
def list_report_versions(
    report_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[ReportVersionRead]:
    return report_service.list_versions(db, current_user, report_id)


@router.get("/reports/{report_id}/export")
def export_report(
    report_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    format: str = Query("pdf", alias="format"),
) -> Response:
    data, media_type, filename = report_service.export(db, current_user, report_id, format)
    if isinstance(data, str):
        data = data.encode("utf-8")
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
