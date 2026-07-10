import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.reports.types import CitationStyle, ReportStatus, ReportType, WritingStyle


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    report_type: Mapped[ReportType] = mapped_column(Enum(ReportType, name="report_type"), index=True)
    citation_style: Mapped[CitationStyle] = mapped_column(
        Enum(CitationStyle, name="citation_style"), default=CitationStyle.ieee
    )
    writing_style: Mapped[WritingStyle] = mapped_column(
        Enum(WritingStyle, name="writing_style"), default=WritingStyle.academic
    )
    title: Mapped[str] = mapped_column(String(500))
    document_ids: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status"), default=ReportStatus.pending, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_version_number: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    versions: Mapped[list["ResearchReportVersion"]] = relationship(
        "ResearchReportVersion",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ResearchReportVersion.version_number",
    )


class ResearchReportVersion(Base):
    __tablename__ = "research_report_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_reports.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer)
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    edited_content: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    quality_report: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    generation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    report: Mapped[ResearchReport] = relationship("ResearchReport", back_populates="versions")
