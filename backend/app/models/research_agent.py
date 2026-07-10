import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.agent.types import AgentStatus, ResearchMode, StepStatus
from app.db.base import Base


class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    goal: Mapped[str] = mapped_column(Text)
    research_mode: Mapped[ResearchMode] = mapped_column(
        Enum(ResearchMode, name="research_mode"), default=ResearchMode.deep_research
    )
    status: Mapped[AgentStatus] = mapped_column(
        Enum(AgentStatus, name="agent_status"), default=AgentStatus.pending, index=True
    )
    plan: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB, nullable=True)
    memory: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    document_ids: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    final_output: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    tools_used: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    documents_used: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    steps: Mapped[list["AgentStep"]] = relationship(
        "AgentStep",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="AgentStep.step_number",
    )


class AgentStep(Base):
    __tablename__ = "agent_steps"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_sessions.id", ondelete="CASCADE"), index=True
    )
    step_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(255))
    tool_name: Mapped[str] = mapped_column(String(64))
    status: Mapped[StepStatus] = mapped_column(
        Enum(StepStatus, name="agent_step_status"), default=StepStatus.pending
    )
    input_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    documents_used: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    progress_message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    artifact_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artifact_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    session: Mapped[AgentSession] = relationship("AgentSession", back_populates="steps")
