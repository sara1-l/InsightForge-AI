from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.schemas.traces import AIResponseTraceRead, AIRetrievalChunkRead


class PipelineStageRead(BaseModel):
    stage: str
    label: str
    status: str
    duration_ms: float | None = None
    metadata: dict[str, Any] = {}


class TimelineEventRead(BaseModel):
    timestamp: datetime
    label: str
    stage: str | None = None
    metadata: dict[str, Any] = {}


class PromptInspectorRead(BaseModel):
    system_prompt_summary: str | None
    retrieved_context_preview: str | None
    document_count: int
    chunk_count: int
    estimated_context_tokens: int | None
    retrieval_query: str | None = None


class ModelObservabilityRead(BaseModel):
    provider: str | None
    model: str | None
    embedding_model: str | None
    latency_ms: float | None
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: float | None
    temperature: float | None = None
    context_window_used: int | None = None


class PerformanceSegmentRead(BaseModel):
    label: str
    duration_ms: float
    percent: float


class PerformanceProfilerRead(BaseModel):
    segments: list[PerformanceSegmentRead]
    total_ms: float


class DebugErrorRead(BaseModel):
    id: str
    timestamp: datetime
    severity: str
    category: str
    message: str
    project_id: UUID | None = None
    document_id: UUID | None = None
    trace_id: UUID | None = None
    agent_session_id: UUID | None = None
    suggested_fix: str | None = None


class ToolExecutionRead(BaseModel):
    order: int
    tool_name: str
    status: str
    duration_ms: float | None
    input_summary: str | None
    output_summary: str | None
    retry_count: int = 0
    success: bool


class RetrievalDebugChunkRead(AIRetrievalChunkRead):
    document_title: str | None = None
    chunk_text_preview: str | None = None


class TraceDebugRead(BaseModel):
    trace: AIResponseTraceRead
    pipeline: list[PipelineStageRead]
    timeline: list[TimelineEventRead]
    prompt_inspector: PromptInspectorRead
    model_observability: ModelObservabilityRead
    performance: PerformanceProfilerRead
    retrieval_chunks: list[RetrievalDebugChunkRead]
    errors: list[DebugErrorRead] = []


class AgentRunDebugRead(BaseModel):
    session_id: UUID
    project_id: UUID
    goal: str
    status: str
    pipeline: list[PipelineStageRead]
    tool_executions: list[ToolExecutionRead]
    timeline: list[TimelineEventRead]
    performance: PerformanceProfilerRead
    errors: list[DebugErrorRead] = []
    trace_id: UUID | None = None


class ProjectDebugOverviewRead(BaseModel):
    project_id: UUID
    recent_traces: list[AIResponseTraceRead]
    recent_errors: list[DebugErrorRead]
    trace_count: int
    agent_run_count: int


class DebugSessionSummaryRead(BaseModel):
    trace_id: UUID
    chat_message_id: UUID | None
    question: str
    surface: str
    created_at: datetime
    total_ms: float | None
    model: str | None
