import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AISurface(str, enum.Enum):
    chat = "chat"
    agent = "agent"
    report = "report"
    discovery = "discovery"


class AIResponseTrace(Base):
    __tablename__ = "ai_response_traces"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_projects.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=True
    )
    chat_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    chat_message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_messages.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
        unique=True,
    )
    agent_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_reports.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    surface: Mapped[AISurface] = mapped_column(
        Enum(AISurface, name="ai_surface"), index=True, nullable=False
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    final_answer: Mapped[str] = mapped_column(Text, nullable=False)
    llm_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    llm_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    retrieval_ms: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    llm_ms: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    total_ms: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Numeric(12, 6), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    evidence_strength_score: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    citation_coverage_score: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    debug_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    retrieval_chunks: Mapped[list["AIRetrievalChunk"]] = relationship(
        "AIRetrievalChunk",
        back_populates="trace",
        cascade="all, delete-orphan",
        order_by="AIRetrievalChunk.retrieved_rank",
    )


class AIRetrievalChunk(Base):
    __tablename__ = "ai_retrieval_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    trace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_response_traces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=True
    )
    chunk_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retrieved_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    similarity_score: Mapped[float | None] = mapped_column(Numeric(8, 6), nullable=True)
    similarity_percent: Mapped[float | None] = mapped_column(Numeric(8, 3), nullable=True)
    chunk_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    used_in_prompt: Mapped[bool] = mapped_column(default=True, nullable=False)
    used_in_final_citation: Mapped[bool] = mapped_column(default=False, nullable=False)
    highlighted_passage: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, default=dict, server_default="{}", nullable=False
    )

    trace: Mapped[AIResponseTrace] = relationship("AIResponseTrace", back_populates="retrieval_chunks")
