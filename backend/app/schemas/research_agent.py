from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.agent.types import AgentStatus, ResearchMode, StepStatus


class StartAgentRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=2000)
    research_mode: ResearchMode = ResearchMode.deep_research
    document_ids: list[UUID] | None = None
    custom_instructions: str | None = None


class AgentPlanStepRead(BaseModel):
    step_id: UUID
    step_number: int
    title: str
    tool_name: str
    description: str | None = None
    rationale: str | None = None
    status: StepStatus
    progress_message: str | None = None
    documents_used: list[str] = Field(default_factory=list)
    artifact_type: str | None = None
    artifact_id: str | None = None


class AgentStepDetailRead(AgentPlanStepRead):
    output_data: dict[str, Any] | None = None


class AgentSessionRead(BaseModel):
    id: UUID
    project_id: UUID
    goal: str
    research_mode: ResearchMode
    status: AgentStatus
    plan: list[AgentPlanStepRead] = Field(default_factory=list)
    memory: dict[str, Any] = Field(default_factory=dict)
    document_ids: list[UUID] | None = None
    final_output: dict[str, Any] | None = None
    tools_used: list[str] = Field(default_factory=list)
    documents_used: list[str] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class AgentSessionDetailRead(AgentSessionRead):
    steps: list[AgentStepDetailRead] = Field(default_factory=list)


class AgentSessionListItem(BaseModel):
    id: UUID
    project_id: UUID
    goal: str
    research_mode: ResearchMode
    status: AgentStatus
    created_at: datetime
    updated_at: datetime


class AgentSessionListResponse(BaseModel):
    items: list[AgentSessionListItem]
    total: int


class ClearMemoryRequest(BaseModel):
    pass
