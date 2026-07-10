import asyncio
import logging
import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import not_found
from app.discovery.base import DiscoveryResultItem, parse_date
from app.discovery.registry import get_provider_registry, list_available_providers
from app.discovery.types import DiscoveryDocumentType
from app.llm.service import llm_service
from app.models.discovery import DiscoverySearch
from app.models.user import User
from app.schemas.discovery import (
    DiscoveryDocumentTypeFilter,
    DiscoveryResultRead,
    DiscoverySearchRequest,
    DiscoverySearchResponse,
    DiscoverySearchSummary,
    DiscoverySortBy,
    RelatedTopicsRead,
    ResearchOverviewRead,
    TopicChainItem,
)

logger = logging.getLogger(__name__)


class DiscoveryOverviewLLM(BaseModel):
    topic_overview: str
    popular_research_areas: list[str] = Field(default_factory=list)
    important_technologies: list[str] = Field(default_factory=list)
    key_researchers: list[str] = Field(default_factory=list)
    emerging_trends: list[str] = Field(default_factory=list)
    suggested_reading_order: list[str] = Field(default_factory=list)


class RelatedTopicsLLM(BaseModel):
    related: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    advanced: list[str] = Field(default_factory=list)
    topic_chain: list[dict[str, str]] = Field(default_factory=list)


def _normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", title.lower().strip())


def _dedupe_results(items: list[DiscoveryResultItem]) -> list[DiscoveryResultItem]:
    seen: set[str] = set()
    unique: list[DiscoveryResultItem] = []
    for item in items:
        key = _normalize_title(item.title)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _filter_by_type(
    items: list[DiscoveryResultItem],
    document_types: list[DiscoveryDocumentTypeFilter] | None,
) -> list[DiscoveryResultItem]:
    if not document_types:
        return items
    allowed = {dt.value for dt in document_types}
    return [item for item in items if item.document_type.value in allowed]


def _sort_results(items: list[DiscoveryResultItem], sort_by: DiscoverySortBy) -> list[DiscoveryResultItem]:
    if sort_by == DiscoverySortBy.date:
        return sorted(
            items,
            key=lambda i: parse_date(i.publication_date) or datetime.min,
            reverse=True,
        )
    if sort_by == DiscoverySortBy.citations:
        return sorted(
            items,
            key=lambda i: i.citation_count or 0,
            reverse=True,
        )
    return sorted(items, key=lambda i: i.trust_score, reverse=True)


class DiscoveryService:
    def get_providers(self) -> list[dict[str, str]]:
        return list_available_providers()

    async def search(
        self,
        db: Session,
        user: User,
        payload: DiscoverySearchRequest,
    ) -> DiscoverySearchResponse:
        registry = get_provider_registry()
        provider_ids = payload.provider_ids or list(registry.keys())
        per_provider = min(
            settings.discovery_max_results_per_provider,
            max(3, payload.max_results // max(len(provider_ids), 1)),
        )

        async def run_provider(provider_id: str) -> tuple[str, list[DiscoveryResultItem]]:
            provider = registry.get(provider_id)
            if provider is None:
                return provider_id, []
            try:
                results = await provider.search(payload.topic, per_provider)
                return provider_id, results
            except Exception as exc:
                logger.warning("Discovery provider %s failed: %s", provider_id, exc)
                return provider_id, []

        tasks = [run_provider(pid) for pid in provider_ids if pid in registry]
        provider_results = await asyncio.gather(*tasks)

        combined: list[DiscoveryResultItem] = []
        providers_used: list[str] = []
        for provider_id, results in provider_results:
            if results:
                providers_used.append(provider_id)
                combined.extend(results)

        combined = _dedupe_results(combined)
        combined = _filter_by_type(combined, payload.document_types)
        combined = _sort_results(combined, payload.sort_by)
        combined = combined[: payload.max_results]

        overview = await self._generate_overview(payload.topic, combined)
        related = await self._generate_related_topics(payload.topic, combined)

        search_record = DiscoverySearch(
            user_id=user.id,
            topic=payload.topic,
            query=payload.topic,
            filters={
                "document_types": [dt.value for dt in payload.document_types] if payload.document_types else None,
                "sort_by": payload.sort_by.value,
                "provider_ids": provider_ids,
            },
            results=[item.to_dict() for item in combined],
            overview=overview.model_dump() if overview else None,
            related_topics=related.model_dump() if related else None,
        )
        db.add(search_record)
        db.commit()
        db.refresh(search_record)

        return DiscoverySearchResponse(
            search_id=search_record.id,
            topic=search_record.topic,
            query=search_record.query,
            results=[DiscoveryResultRead(**item.to_dict()) for item in combined],
            overview=overview,
            related_topics=related,
            providers_used=providers_used,
            total_results=len(combined),
        )

    def get_search(self, db: Session, user: User, search_id: UUID) -> DiscoverySearch:
        search = db.get(DiscoverySearch, search_id)
        if search is None or search.user_id != user.id:
            raise not_found("Discovery search")
        return search

    def get_history(self, db: Session, user: User, limit: int = 20) -> dict:
        recent = list(
            db.scalars(
                select(DiscoverySearch)
                .where(DiscoverySearch.user_id == user.id)
                .order_by(DiscoverySearch.created_at.desc())
                .limit(limit)
            ).all()
        )
        favorites = list(
            db.scalars(
                select(DiscoverySearch)
                .where(DiscoverySearch.user_id == user.id, DiscoverySearch.is_favorite.is_(True))
                .order_by(DiscoverySearch.created_at.desc())
                .limit(limit)
            ).all()
        )
        return {"recent": recent, "favorites": favorites}

    def toggle_favorite(self, db: Session, user: User, search_id: UUID, is_favorite: bool) -> DiscoverySearch:
        search = self.get_search(db, user, search_id)
        search.is_favorite = is_favorite
        db.commit()
        db.refresh(search)
        return search

    def to_summary(self, search: DiscoverySearch) -> DiscoverySearchSummary:
        return DiscoverySearchSummary(
            id=search.id,
            topic=search.topic,
            query=search.query,
            is_favorite=search.is_favorite,
            total_results=len(search.results or []),
            created_at=search.created_at.isoformat(),
        )

    async def _generate_overview(
        self, topic: str, results: list[DiscoveryResultItem]
    ) -> ResearchOverviewRead | None:
        if not results:
            return None
        titles = "\n".join(f"- {r.title} ({r.source.value})" for r in results[:12])
        system = (
            "You are a research discovery assistant for InsightForge AI. "
            "Synthesize a helpful research briefing from search results."
        )
        user_prompt = (
            f"Research topic: {topic}\n\n"
            f"Top discovered resources:\n{titles}\n\n"
            "Provide a structured research briefing."
        )
        try:
            llm_result = llm_service.generate_structured_response(
                system, user_prompt, DiscoveryOverviewLLM
            )
            return ResearchOverviewRead(**llm_result.model_dump())
        except Exception as exc:
            logger.warning("Discovery overview LLM failed: %s", exc)
            return ResearchOverviewRead(
                topic_overview=f"Found {len(results)} resources related to {topic}.",
                popular_research_areas=[r.title for r in results[:3]],
                suggested_reading_order=[r.title for r in results[:5]],
            )

    async def _generate_related_topics(
        self, topic: str, results: list[DiscoveryResultItem]
    ) -> RelatedTopicsRead | None:
        system = (
            "You are a research taxonomy expert. Suggest related topics for a research discovery platform."
        )
        user_prompt = (
            f"Main topic: {topic}\n"
            f"Sample resources: {', '.join(r.title for r in results[:8])}\n"
            "Suggest related topics, prerequisites, advanced topics, and a topic chain."
        )
        try:
            llm_result = llm_service.generate_structured_response(
                system, user_prompt, RelatedTopicsLLM
            )
            chain = [
                TopicChainItem(topic=item.get("topic", ""), level=item.get("level", ""))
                for item in llm_result.topic_chain
                if item.get("topic")
            ]
            return RelatedTopicsRead(
                related=llm_result.related,
                prerequisites=llm_result.prerequisites,
                advanced=llm_result.advanced,
                topic_chain=chain,
            )
        except Exception as exc:
            logger.warning("Related topics LLM failed: %s", exc)
            return RelatedTopicsRead(
                related=[topic],
                prerequisites=[],
                advanced=[],
                topic_chain=[TopicChainItem(topic=topic, level="current")],
            )


discovery_service = DiscoveryService()
