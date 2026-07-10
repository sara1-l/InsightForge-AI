from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class KnowledgeDocumentType(str, Enum):
    research_paper = "research_paper"
    business_report = "business_report"
    technical_documentation = "technical_documentation"
    study_notes = "study_notes"
    other = "other"


class KnowledgeStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class InsightAction(str, Enum):
    explain_beginner = "explain_beginner"
    technical_summary = "technical_summary"
    executive_summary = "executive_summary"
    bullet_summary = "bullet_summary"
    five_key_takeaways = "five_key_takeaways"
    study_notes = "study_notes"
    revision_notes = "revision_notes"
    flashcards = "flashcards"
    mcqs = "mcqs"
    interview_questions = "interview_questions"
    presentation_outline = "presentation_outline"


class NamedEntitySchema(BaseModel):
    name: str
    type: str


class ImportantNumberSchema(BaseModel):
    label: str
    value: str
    context: str | None = None


class TypeSpecificInsightsSchema(BaseModel):
    revenue: str | None = None
    growth: str | None = None
    risks: list[str] | None = None
    architecture: str | None = None
    components: list[str] | None = None
    workflow: str | None = None
    topics: list[str] | None = None
    definitions: list[str] | None = None
    important_concepts: list[str] | None = None


class ExtractedKnowledgeSchema(BaseModel):
    main_topic: str | None = None
    document_type: KnowledgeDocumentType = KnowledgeDocumentType.other
    problem_statement: str | None = None
    objectives: list[str] | None = None
    methodology: str | None = None
    technologies_used: list[str] | None = None
    dataset_used: str | None = None
    algorithms_mentioned: list[str] | None = None
    key_findings: list[str] | None = None
    results: str | None = None
    important_numbers: list[ImportantNumberSchema] | None = None
    limitations: list[str] | None = None
    future_work: list[str] | None = None
    keywords: list[str] | None = None
    named_entities: list[NamedEntitySchema] | None = None
    references: list[str] | None = None
    type_specific: TypeSpecificInsightsSchema | None = None


class DocumentKnowledgeRead(BaseModel):
    document_id: UUID
    status: KnowledgeStatus
    confidence: str | None
    low_confidence: bool
    knowledge: ExtractedKnowledgeSchema | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class InsightActionRequest(BaseModel):
    action: InsightAction


class InsightCitationRead(BaseModel):
    chunk_index: int
    similarity_score: float
    excerpt: str


class InsightActionResponse(BaseModel):
    action: InsightAction
    content: str
    confidence: str
    low_confidence: bool
    citations: list[InsightCitationRead]
