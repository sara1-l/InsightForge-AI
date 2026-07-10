from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_trace import AISurface


class AIRetrievalChunkCreate(BaseModel):
    document_id: UUID | None = None
    chunk_id: UUID | None = None
    chunk_index: int
    page_number: int | None = None
    retrieved_rank: int
    similarity_score: float | None = None
    similarity_percent: float | None = None
    chunk_length: int | None = None
    used_in_prompt: bool = True
    used_in_final_citation: bool = False
    highlighted_passage: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AIResponseTraceCreate(BaseModel):
    user_id: UUID
    project_id: UUID | None = None
    document_id: UUID | None = None
    chat_session_id: UUID | None = None
    chat_message_id: UUID | None = None
    agent_session_id: UUID | None = None
    report_id: UUID | None = None
    surface: AISurface
    question: str
    final_answer: str
    llm_provider: str | None = None
    llm_model: str | None = None
    embedding_model: str | None = None
    retrieval_ms: float | None = None
    llm_ms: float | None = None
    total_ms: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    estimated_cost_usd: float | None = None
    confidence_score: float | None = None
    evidence_strength_score: float | None = None
    citation_coverage_score: float | None = None


class AIRetrievalChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trace_id: UUID
    document_id: UUID | None
    chunk_id: UUID | None
    chunk_index: int
    page_number: int | None
    retrieved_rank: int
    similarity_score: float | None
    similarity_percent: float | None
    chunk_length: int | None
    used_in_prompt: bool
    used_in_final_citation: bool
    highlighted_passage: str | None
    metadata: dict[str, Any]


class AIResponseTraceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    project_id: UUID | None
    document_id: UUID | None
    chat_session_id: UUID | None
    chat_message_id: UUID | None
    agent_session_id: UUID | None
    report_id: UUID | None
    surface: AISurface
    question: str
    final_answer: str
    llm_provider: str | None
    llm_model: str | None
    embedding_model: str | None
    retrieval_ms: float | None
    llm_ms: float | None
    total_ms: float | None
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: float | None
    confidence_score: float | None
    evidence_strength_score: float | None
    citation_coverage_score: float | None
    created_at: datetime
    retrieval_chunks: list[AIRetrievalChunkRead]


class ExplainabilitySeriesPoint(BaseModel):
    trace_id: UUID
    created_at: datetime
    confidence_score: float | None
    evidence_strength_score: float | None
    citation_coverage_score: float | None


class TraceDocumentSummaryRead(BaseModel):
    document_id: UUID
    document_title: str
    citation_count: int
    average_similarity_score: float | None
    average_confidence_score: float | None = None


class ExplainabilityOverviewRead(BaseModel):
    trace_count: int
    average_confidence_score: float | None
    average_evidence_strength_score: float | None
    average_citation_coverage_score: float | None
    average_latency_ms: float | None
    average_cost_usd: float | None
    latest_traces: list[AIResponseTraceRead]
    confidence_history: list[ExplainabilitySeriesPoint]
    most_cited_documents: list[TraceDocumentSummaryRead]
