import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class NoteSourceType(str, enum.Enum):
    project = "project"
    document = "document"
    ai_response = "ai_response"


class NoteFormat(str, enum.Enum):
    markdown = "markdown"


class BookmarkTargetType(str, enum.Enum):
    chat_message = "chat_message"
    discovery_result = "discovery_result"
    document = "document"
    search_result = "search_result"


class FavoriteTargetType(str, enum.Enum):
    project = "project"
    document = "document"
    discovery_result = "discovery_result"


class TagTargetType(str, enum.Enum):
    project = "project"
    document = "document"
    note = "note"
    bookmark = "bookmark"
    discovery_result = "discovery_result"


class ReadingState(str, enum.Enum):
    not_started = "not_started"
    reading = "reading"
    completed = "completed"


class ActivityType(str, enum.Enum):
    project_created = "project_created"
    document_uploaded = "document_uploaded"
    document_imported = "document_imported"
    ai_summary_generated = "ai_summary_generated"
    question_asked = "question_asked"
    note_created = "note_created"
    note_updated = "note_updated"
    bookmark_created = "bookmark_created"
    favorite_added = "favorite_added"
    reading_status_updated = "reading_status_updated"
    tag_applied = "tag_applied"
    report_generated = "report_generated"
    report_updated = "report_updated"
    agent_run_started = "agent_run_started"
    agent_run_completed = "agent_run_completed"


class WorkspaceNote(Base):
    __tablename__ = "workspace_notes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    chat_message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL"), index=True
    )
    source_type: Mapped[NoteSourceType] = mapped_column(
        Enum(NoteSourceType, name="note_source_type"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    format: Mapped[NoteFormat] = mapped_column(
        Enum(NoteFormat, name="note_format"), default=NoteFormat.markdown, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="workspace_notes")
    project: Mapped["ResearchProject | None"] = relationship("ResearchProject", back_populates="notes")
    document: Mapped["Document | None"] = relationship("Document", back_populates="notes")
    chat_message: Mapped["ChatMessage | None"] = relationship("ChatMessage", back_populates="notes")
    tag_assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="note", cascade="all, delete-orphan"
    )


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    target_type: Mapped[BookmarkTargetType] = mapped_column(
        Enum(BookmarkTargetType, name="bookmark_target_type"), nullable=False
    )
    target_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(String(1024))
    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="bookmarks")
    project: Mapped["ResearchProject | None"] = relationship("ResearchProject", back_populates="bookmarks")
    document: Mapped["Document | None"] = relationship("Document", back_populates="bookmarks")
    tag_assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="bookmark", cascade="all, delete-orphan"
    )


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_favorites_target"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    target_type: Mapped[FavoriteTargetType] = mapped_column(
        Enum(FavoriteTargetType, name="favorite_target_type"), nullable=False
    )
    target_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="favorites")
    project: Mapped["ResearchProject | None"] = relationship("ResearchProject", back_populates="favorites")
    document: Mapped["Document | None"] = relationship("Document", back_populates="favorites")


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_tags_user_name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    color: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="tags")
    assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="tag", cascade="all, delete-orphan"
    )


class TagAssignment(Base):
    __tablename__ = "tag_assignments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_type: Mapped[TagTargetType] = mapped_column(
        Enum(TagTargetType, name="tag_target_type"), nullable=False
    )
    target_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    note_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspace_notes.id", ondelete="CASCADE"), index=True
    )
    bookmark_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bookmarks.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="tag_assignments")
    tag: Mapped["Tag"] = relationship("Tag", back_populates="assignments")
    project: Mapped["ResearchProject | None"] = relationship("ResearchProject", back_populates="tag_assignments")
    document: Mapped["Document | None"] = relationship("Document", back_populates="tag_assignments")
    note: Mapped["WorkspaceNote | None"] = relationship("WorkspaceNote", back_populates="tag_assignments")
    bookmark: Mapped["Bookmark | None"] = relationship("Bookmark", back_populates="tag_assignments")


class ReadingStatus(Base):
    __tablename__ = "reading_statuses"
    __table_args__ = (UniqueConstraint("user_id", "document_id", name="uq_reading_status_user_document"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[ReadingState] = mapped_column(
        Enum(ReadingState, name="reading_state"), default=ReadingState.not_started, nullable=False
    )
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="reading_statuses")
    document: Mapped["Document"] = relationship("Document", back_populates="reading_status")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    activity_type: Mapped[ActivityType] = mapped_column(
        Enum(ActivityType, name="activity_type"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="activity_logs")
    project: Mapped["ResearchProject | None"] = relationship("ResearchProject", back_populates="activity_logs")
    document: Mapped["Document | None"] = relationship("Document", back_populates="activity_logs")


from app.models.chat import ChatMessage  # noqa: E402
from app.models.document import Document  # noqa: E402
from app.models.research_project import ResearchProject  # noqa: E402
from app.models.user import User  # noqa: E402
