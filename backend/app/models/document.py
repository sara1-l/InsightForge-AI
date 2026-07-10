import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DocumentStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, name="document_status"),
        default=DocumentStatus.pending,
        nullable=False,
    )
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    tables_data: Mapped[list[Any]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="documents")
    user: Mapped["User"] = relationship("User", back_populates="documents")
    processing_logs: Mapped[list["DocumentProcessingLog"]] = relationship(
        "DocumentProcessingLog", back_populates="document", cascade="all, delete-orphan"
    )
    chunks: Mapped[list["DocumentChunk"]] = relationship(
        "DocumentChunk", back_populates="document", cascade="all, delete-orphan"
    )
    knowledge: Mapped["DocumentKnowledge | None"] = relationship(
        "DocumentKnowledge", back_populates="document", cascade="all, delete-orphan", uselist=False
    )
    notes: Mapped[list["WorkspaceNote"]] = relationship(
        "WorkspaceNote", back_populates="document", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[list["Bookmark"]] = relationship(
        "Bookmark", back_populates="document", cascade="all, delete-orphan"
    )
    favorites: Mapped[list["Favorite"]] = relationship(
        "Favorite", back_populates="document", cascade="all, delete-orphan"
    )
    tag_assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="document", cascade="all, delete-orphan"
    )
    reading_status: Mapped["ReadingStatus | None"] = relationship(
        "ReadingStatus", back_populates="document", cascade="all, delete-orphan", uselist=False
    )
    activity_logs: Mapped[list["ActivityLog"]] = relationship(
        "ActivityLog", back_populates="document", cascade="all, delete-orphan"
    )


from app.models.workspace import (  # noqa: E402
    ActivityLog,
    Bookmark,
    Favorite,
    ReadingStatus,
    TagAssignment,
    WorkspaceNote,
)
from app.models.document_chunk import DocumentChunk  # noqa: E402
from app.models.document_knowledge import DocumentKnowledge  # noqa: E402
from app.models.document_processing_log import DocumentProcessingLog  # noqa: E402
from app.models.research_project import ResearchProject  # noqa: E402
from app.models.user import User  # noqa: E402
