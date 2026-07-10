import time
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.retrieval.ranking import group_results_by_document
from app.schemas.search import (
    DocumentChunksDebugResponse,
    DocumentResultGroup,
    ProjectChunksOverviewResponse,
    ProjectRetrievalStatsResponse,
    RetrievalInspectRequest,
    RetrievalInspectResponse,
    SemanticSearchRequest,
    SemanticSearchResponse,
    SemanticSearchResult,
)
from app.services.retrieval_debug_service import retrieval_debug_service
from app.services.retrieval_service import retrieval_service

router = APIRouter(tags=["retrieval"])


@router.get("/projects/{project_id}/retrieval/stats", response_model=ProjectRetrievalStatsResponse)
def get_project_retrieval_stats(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectRetrievalStatsResponse:
    stats = retrieval_debug_service.get_project_stats(db, current_user, project_id)
    return ProjectRetrievalStatsResponse.model_validate(stats)


@router.get(
    "/projects/{project_id}/retrieval/chunks",
    response_model=ProjectChunksOverviewResponse,
)
def get_project_chunks_overview(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProjectChunksOverviewResponse:
    overview = retrieval_debug_service.get_project_chunks_overview(db, current_user, project_id)
    return ProjectChunksOverviewResponse.model_validate(overview)


@router.get(
    "/projects/{project_id}/documents/{document_id}/chunks",
    response_model=DocumentChunksDebugResponse,
)
def get_document_chunks(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentChunksDebugResponse:
    payload = retrieval_debug_service.get_document_chunks(
        db, current_user, project_id, document_id
    )
    return DocumentChunksDebugResponse.model_validate(payload)


@router.post("/search/semantic", response_model=SemanticSearchResponse)
def semantic_search(
    payload: SemanticSearchRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SemanticSearchResponse:
    started = time.perf_counter()
    results = retrieval_service.semantic_search(
        db,
        current_user,
        payload.query,
        project_id=payload.project_id,
        top_k=payload.top_k,
    )
    retrieval_ms = round((time.perf_counter() - started) * 1000, 2)
    matched_document_count = len({item["document_id"] for item in results})
    searched_document_count = retrieval_service.count_searchable_documents(
        db, current_user, payload.project_id
    )
    grouped = group_results_by_document(results)
    return SemanticSearchResponse(
        query=payload.query,
        project_id=payload.project_id,
        searched_document_count=searched_document_count,
        matched_document_count=matched_document_count,
        results=[SemanticSearchResult.model_validate(item) for item in results],
        grouped_results=[DocumentResultGroup.model_validate(group) for group in grouped],
        retrieval_ms=retrieval_ms,
    )


@router.post(
    "/projects/{project_id}/retrieval/inspect",
    response_model=RetrievalInspectResponse,
)
def inspect_retrieval(
    project_id: UUID,
    payload: RetrievalInspectRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RetrievalInspectResponse:
    result = retrieval_debug_service.inspect_retrieval(
        db,
        current_user,
        project_id,
        payload.query,
        top_k=payload.top_k,
        simulate_llm=payload.simulate_llm,
    )
    return RetrievalInspectResponse.model_validate(result)
