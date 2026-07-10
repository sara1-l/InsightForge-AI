from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class DiscoveryDocumentTypeFilter(str, Enum):
    research_paper = "research_paper"
    news = "news"
    technical_documentation = "technical_documentation"
    government_report = "government_report"
    dataset = "dataset"


class DiscoverySortBy(str, Enum):
    relevance = "relevance"
    date = "date"
    citations = "citations"


class DiscoverySearchRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=512)
    document_types: list[DiscoveryDocumentTypeFilter] | None = None
    sort_by: DiscoverySortBy = DiscoverySortBy.relevance
    provider_ids: list[str] | None = None
    max_results: int = Field(default=40, ge=5, le=80)


class DiscoveryResultRead(BaseModel):
    external_id: str
    source: str
    title: str
    authors: list[str]
    publication_date: str | None
    abstract: str | None
    document_type: str
    url: str
    pdf_url: str | None
    trust_score: float
    tags: list[str]
    citation_count: int | None = None
    metadata: dict = Field(default_factory=dict)


class TopicChainItem(BaseModel):
    topic: str
    level: str


class RelatedTopicsRead(BaseModel):
    related: list[str]
    prerequisites: list[str]
    advanced: list[str]
    topic_chain: list[TopicChainItem]


class ResearchOverviewRead(BaseModel):
    topic_overview: str
    popular_research_areas: list[str]
    important_technologies: list[str]
    key_researchers: list[str]
    emerging_trends: list[str]
    suggested_reading_order: list[str]


class DiscoverySearchResponse(BaseModel):
    search_id: UUID
    topic: str
    query: str
    results: list[DiscoveryResultRead]
    overview: ResearchOverviewRead | None
    related_topics: RelatedTopicsRead | None
    providers_used: list[str]
    total_results: int


class DiscoverySearchSummary(BaseModel):
    id: UUID
    topic: str
    query: str
    is_favorite: bool
    total_results: int
    created_at: str


class DiscoveryHistoryResponse(BaseModel):
    recent: list[DiscoverySearchSummary]
    favorites: list[DiscoverySearchSummary]
    imported: list["DiscoveryImportRead"]


class DiscoveryImportItem(BaseModel):
    external_id: str


class DiscoveryImportRequest(BaseModel):
    project_id: UUID
    search_id: UUID | None = None
    items: list[DiscoveryImportItem]


class DiscoveryImportRead(BaseModel):
    id: UUID
    project_id: UUID
    document_id: UUID | None
    external_id: str
    source: str
    title: str
    status: str
    error_message: str | None
    created_at: str


class DiscoveryImportResponse(BaseModel):
    imports: list[DiscoveryImportRead]


class DiscoveryProviderInfo(BaseModel):
    id: str
    name: str


class ToggleFavoriteRequest(BaseModel):
    is_favorite: bool
