import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DiscoveryImportStatus(str, enum.Enum):
    pending = "pending"
    downloading = "downloading"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class DiscoverySearch(Base):
    __tablename__ = "discovery_searches"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic: Mapped[str] = mapped_column(String(512), nullable=False)
    query: Mapped[str] = mapped_column(String(512), nullable=False)
    filters: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    results: Mapped[list[Any]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    overview: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    related_topics: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="discovery_searches")
    imports: Mapped[list["DiscoveryImport"]] = relationship(
        "DiscoveryImport", back_populates="search", cascade="all, delete-orphan"
    )


class DiscoveryImport(Base):
    __tablename__ = "discovery_imports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    search_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("discovery_searches.id", ondelete="SET NULL"), index=True, nullable=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), index=True, nullable=True
    )
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[DiscoveryImportStatus] = mapped_column(
        Enum(DiscoveryImportStatus, name="discovery_import_status"),
        default=DiscoveryImportStatus.pending,
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    search: Mapped["DiscoverySearch | None"] = relationship("DiscoverySearch", back_populates="imports")
    user: Mapped["User"] = relationship("User", back_populates="discovery_imports")
    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="discovery_imports")
    document: Mapped["Document | None"] = relationship("Document")


from app.models.document import Document  # noqa: E402
from app.models.research_project import ResearchProject  # noqa: E402
from app.models.user import User  # noqa: E402
