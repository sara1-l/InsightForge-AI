from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project_intelligence import (
    AnalyzeProjectRequest,
    CompareDocumentsRequest,
    ComparisonResult,
    GapAnalysisResult,
    ProjectIntelligenceRead,
    ProjectIntelligenceSnapshot,
    ProjectSynthesis,
    RecommendationsResult,
    TrendAnalysis,
)
from app.services.project_intelligence_persistence import project_intelligence_service
from app.services.project_intelligence_service import project_intelligence_engine
from app.services.project_service import project_service

router = APIRouter(tags=["intelligence"])


@router.get("/projects/{project_id}/intelligence", response_model=ProjectIntelligenceRead)
def get_project_intelligence(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectIntelligenceRead:
    return project_intelligence_service.get_intelligence(db, current_user, project_id)


@router.post("/projects/{project_id}/intelligence/analyze", response_model=ProjectIntelligenceRead)
def analyze_project(
    project_id: UUID,
    payload: AnalyzeProjectRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectIntelligenceRead:
    return project_intelligence_service.analyze_project(
        db, current_user, project_id, force=payload.force
    )


@router.get(
    "/projects/{project_id}/intelligence/synthesis",
    response_model=ProjectSynthesis,
)
def get_project_synthesis(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectSynthesis:
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    if snapshot and snapshot.synthesis:
        return snapshot.synthesis
    return project_intelligence_engine.synthesize(db, current_user, project_id)


@router.get(
    "/projects/{project_id}/intelligence/trends",
    response_model=TrendAnalysis,
)
def get_project_trends(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TrendAnalysis:
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    if snapshot and snapshot.trends:
        return snapshot.trends
    return project_intelligence_engine.compute_trends(db, current_user, project_id)


@router.get(
    "/projects/{project_id}/intelligence/gaps",
    response_model=GapAnalysisResult,
)
def get_project_gaps(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> GapAnalysisResult:
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    if snapshot and snapshot.gaps:
        return snapshot.gaps
    return project_intelligence_engine.analyze_gaps(db, current_user, project_id)


@router.get(
    "/projects/{project_id}/intelligence/recommendations",
    response_model=RecommendationsResult,
)
def get_project_recommendations(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RecommendationsResult:
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    if snapshot and snapshot.recommendations:
        return snapshot.recommendations
    return project_intelligence_engine.generate_recommendations(db, current_user, project_id)


@router.post(
    "/projects/{project_id}/intelligence/compare",
    response_model=ComparisonResult,
)
def compare_documents(
    project_id: UUID,
    payload: CompareDocumentsRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ComparisonResult:
    return project_intelligence_engine.compare_documents(
        db, current_user, project_id, payload.document_ids
    )


@router.get("/projects/{project_id}/intelligence/export")
def export_intelligence_report(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    format: Annotated[str, Query(pattern="^(pdf|docx)$")] = "pdf",
) -> Response:
    project = project_service.get_project(db, current_user, project_id)
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    content, media_type, filename = project_intelligence_engine.export_report(
        db,
        current_user,
        project_id,
        fmt=format,
        snapshot=snapshot,
        project_name=project.name,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/projects/{project_id}/intelligence/snapshot",
    response_model=ProjectIntelligenceSnapshot,
)
def get_intelligence_snapshot(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectIntelligenceSnapshot:
    snapshot = project_intelligence_service.get_snapshot(db, current_user, project_id)
    if snapshot is not None:
        return snapshot
    return project_intelligence_engine.build_snapshot(db, current_user, project_id)
