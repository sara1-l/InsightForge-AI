from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.discovery import (
    DiscoveryHistoryResponse,
    DiscoveryImportRequest,
    DiscoveryImportResponse,
    DiscoveryProviderInfo,
    DiscoverySearchRequest,
    DiscoverySearchResponse,
    DiscoverySearchSummary,
    ToggleFavoriteRequest,
)
from app.services.discovery_import_service import discovery_import_service
from app.services.discovery_service import discovery_service

router = APIRouter(tags=["discovery"])


@router.get("/discovery/providers", response_model=list[DiscoveryProviderInfo])
def list_discovery_providers(
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[DiscoveryProviderInfo]:
    return [DiscoveryProviderInfo(**p) for p in discovery_service.get_providers()]


@router.post("/discovery/search", response_model=DiscoverySearchResponse)
async def search_discovery(
    payload: DiscoverySearchRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DiscoverySearchResponse:
    return await discovery_service.search(db, current_user, payload)


@router.get("/discovery/history", response_model=DiscoveryHistoryResponse)
def get_discovery_history(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(default=20, ge=1, le=50),
) -> DiscoveryHistoryResponse:
    history = discovery_service.get_history(db, current_user, limit=limit)
    imported = discovery_import_service.list_imports(db, current_user, limit=limit)
    return DiscoveryHistoryResponse(
        recent=[discovery_service.to_summary(s) for s in history["recent"]],
        favorites=[discovery_service.to_summary(s) for s in history["favorites"]],
        imported=imported,
    )


@router.get("/discovery/searches/{search_id}", response_model=DiscoverySearchResponse)
def get_discovery_search(
    search_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DiscoverySearchResponse:
    search = discovery_service.get_search(db, current_user, search_id)
    from app.schemas.discovery import DiscoveryResultRead, RelatedTopicsRead, ResearchOverviewRead

    overview = ResearchOverviewRead(**search.overview) if search.overview else None
    related = RelatedTopicsRead(**search.related_topics) if search.related_topics else None
    return DiscoverySearchResponse(
        search_id=search.id,
        topic=search.topic,
        query=search.query,
        results=[DiscoveryResultRead(**r) for r in search.results or []],
        overview=overview,
        related_topics=related,
        providers_used=search.filters.get("provider_ids") or [],
        total_results=len(search.results or []),
    )


@router.patch("/discovery/searches/{search_id}/favorite", response_model=DiscoverySearchSummary)
def toggle_discovery_favorite(
    search_id: UUID,
    payload: ToggleFavoriteRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DiscoverySearchSummary:
    search = discovery_service.toggle_favorite(db, current_user, search_id, payload.is_favorite)
    return discovery_service.to_summary(search)


@router.post("/discovery/import", response_model=DiscoveryImportResponse)
async def import_discovery_results(
    payload: DiscoveryImportRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DiscoveryImportResponse:
    imports = await discovery_import_service.import_items(
        db, current_user, payload, background_tasks
    )
    return DiscoveryImportResponse(imports=imports)
