from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class IntelligenceStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class EvidenceCitation(BaseModel):
    document_id: UUID
    document_title: str
    chunk_index: int | None = None
    excerpt: str
    similarity_score: float | None = None


class ComparisonFieldRow(BaseModel):
    field: str
    values: dict[str, str | None]


class DocumentComparisonSummary(BaseModel):
    document_id: UUID
    document_title: str
    main_topic: str | None = None
    document_type: str | None = None


class ComparisonResult(BaseModel):
    documents: list[DocumentComparisonSummary]
    rows: list[ComparisonFieldRow]
    differences: list[str] = Field(default_factory=list)
    citations: list[EvidenceCitation] = Field(default_factory=list)


class TrendItem(BaseModel):
    name: str
    count: int
    document_titles: list[str]


class TrendAnalysis(BaseModel):
    common_topics: list[TrendItem]
    algorithms: list[TrendItem]
    technologies: list[TrendItem]
    datasets: list[TrendItem]
    limitations: list[TrendItem]
    emerging_areas: list[TrendItem]


class ResearchGap(BaseModel):
    topic: str
    description: str
    gap_type: str
    evidence: list[EvidenceCitation]
    confidence: str


class GapAnalysisResult(BaseModel):
    missing_topics: list[ResearchGap]
    weakly_studied_areas: list[ResearchGap]
    contradictory_findings: list[ResearchGap]
    future_opportunities: list[ResearchGap]
    low_confidence: bool = False


class Recommendation(BaseModel):
    title: str
    description: str
    category: str
    rationale: str
    evidence: list[EvidenceCitation]
    confidence: str


class RecommendationsResult(BaseModel):
    future_research_directions: list[Recommendation]
    suggested_experiments: list[Recommendation]
    related_topics: list[Recommendation]
    recommended_papers: list[Recommendation]
    learning_roadmap: list[Recommendation]
    low_confidence: bool = False


class ProjectSynthesis(BaseModel):
    executive_summary: str
    key_findings: list[str]
    consensus: list[str]
    disagreements: list[str]
    important_numbers: list[str]
    overall_conclusion: str
    documents_analyzed: list[str]
    citations: list[EvidenceCitation]
    confidence: str
    low_confidence: bool = False


class ProjectIntelligenceSnapshot(BaseModel):
    synthesis: ProjectSynthesis | None = None
    trends: TrendAnalysis | None = None
    gaps: GapAnalysisResult | None = None
    recommendations: RecommendationsResult | None = None
    top_technologies: list[TrendItem] = Field(default_factory=list)
    top_algorithms: list[TrendItem] = Field(default_factory=list)
    top_concepts: list[TrendItem] = Field(default_factory=list)
    document_count: int = 0
    analyzed_document_ids: list[UUID] = Field(default_factory=list)


class ProjectIntelligenceRead(BaseModel):
    project_id: UUID
    status: IntelligenceStatus
    snapshot: ProjectIntelligenceSnapshot | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class CompareDocumentsRequest(BaseModel):
    document_ids: list[UUID] = Field(min_length=2, max_length=10)


class AnalyzeProjectRequest(BaseModel):
    force: bool = False
