from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AnalyticsMetricPoint(BaseModel):
    date: str
    value: float


class AnalyticsCountPoint(BaseModel):
    date: str
    count: int


class AnalyticsCategoryValue(BaseModel):
    label: str
    value: float


class AnalyticsOverviewRead(BaseModel):
    total_ai_questions: int
    total_ai_responses: int
    average_confidence: float | None
    average_evidence_strength: float | None
    average_citation_coverage: float | None
    average_retrieval_similarity: float | None
    average_latency_ms: float | None
    average_response_time_ms: float | None
    total_tokens_used: int
    estimated_total_cost_usd: float
    reports_generated: int
    discovery_imports: int
    daily_ai_usage: list[AnalyticsCountPoint]
    questions_per_day: list[AnalyticsCountPoint]
    token_usage_trend: list[AnalyticsMetricPoint]
    confidence_trend: list[AnalyticsMetricPoint]
    latency_trend: list[AnalyticsMetricPoint]
    cost_trend: list[AnalyticsMetricPoint]
    document_usage: list[AnalyticsCategoryValue]
    most_asked_topics: list[AnalyticsCategoryValue]
    most_used_documents: list[AnalyticsCategoryValue]
    scoreboard: list[AnalyticsCategoryValue]


class DocumentAnalyticsItemRead(BaseModel):
    document_id: UUID
    document_title: str
    status: str
    times_retrieved: int
    times_cited: int
    average_similarity: float | None
    average_confidence: float | None
    last_used_at: datetime | None
    trust_score: float
    ocr_quality: str
    metadata_quality: str
    embedding_status: str
    reading_status: str


class DocumentAnalyticsResponseRead(BaseModel):
    documents: list[DocumentAnalyticsItemRead]


class ProjectHealthRead(BaseModel):
    score: float
    label: str
    recommendations: list[str]
    documents_indexed: int
    ocr_success_rate: float
    embedding_success_rate: float
    metadata_completeness_rate: float
    average_confidence: float | None
    average_citation_coverage: float | None
    duplicate_documents: int
    missing_summaries: int
    missing_embeddings: int


class SearchAnalyticsRead(BaseModel):
    most_common_queries: list[AnalyticsCategoryValue]
    recent_queries: list[str]
    query_frequency: list[AnalyticsCategoryValue]
    average_retrieval_score: float | None
    average_matching_documents: float | None


class ProjectAnalyticsRead(BaseModel):
    project_id: UUID
    project_name: str
    health: ProjectHealthRead
    search_analytics: SearchAnalyticsRead


class UserInsightsRead(BaseModel):
    most_active_day: str | None
    favorite_ai_tool: str | None
    most_used_search_query: str | None
    average_chat_length: float | None
    average_tokens_per_conversation: float | None
    most_active_project: str | None
    recent_activity: list[dict[str, Any]]


class UserAnalyticsRead(BaseModel):
    insights: UserInsightsRead


class ModelAnalyticsItemRead(BaseModel):
    provider: str
    model: str
    usage_count: int
    average_tokens: float | None
    average_cost_usd: float | None
    average_latency_ms: float | None


class ModelAnalyticsRead(BaseModel):
    most_used_model: str | None
    provider_distribution: list[AnalyticsCategoryValue]
    models: list[ModelAnalyticsItemRead]


class TimelineEventRead(BaseModel):
    id: str
    kind: str
    title: str
    description: str | None = None
    created_at: datetime
    metadata: dict[str, Any] = {}


class TimelineAnalyticsRead(BaseModel):
    events: list[TimelineEventRead]
