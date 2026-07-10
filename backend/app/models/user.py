import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    research_projects: Mapped[list["ResearchProject"]] = relationship(
        "ResearchProject", back_populates="user", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(
        "Document", back_populates="user", cascade="all, delete-orphan"
    )
    discovery_searches: Mapped[list["DiscoverySearch"]] = relationship(
        "DiscoverySearch", back_populates="user", cascade="all, delete-orphan"
    )
    discovery_imports: Mapped[list["DiscoveryImport"]] = relationship(
        "DiscoveryImport", back_populates="user", cascade="all, delete-orphan"
    )
    workspace_notes: Mapped[list["WorkspaceNote"]] = relationship(
        "WorkspaceNote", back_populates="user", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[list["Bookmark"]] = relationship(
        "Bookmark", back_populates="user", cascade="all, delete-orphan"
    )
    favorites: Mapped[list["Favorite"]] = relationship(
        "Favorite", back_populates="user", cascade="all, delete-orphan"
    )
    tags: Mapped[list["Tag"]] = relationship(
        "Tag", back_populates="user", cascade="all, delete-orphan"
    )
    tag_assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="user", cascade="all, delete-orphan"
    )
    reading_statuses: Mapped[list["ReadingStatus"]] = relationship(
        "ReadingStatus", back_populates="user", cascade="all, delete-orphan"
    )
    activity_logs: Mapped[list["ActivityLog"]] = relationship(
        "ActivityLog", back_populates="user", cascade="all, delete-orphan"
    )


from app.models.workspace import (  # noqa: E402
    ActivityLog,
    Bookmark,
    Favorite,
    ReadingStatus,
    Tag,
    TagAssignment,
    WorkspaceNote,
)
from app.models.discovery import DiscoveryImport, DiscoverySearch  # noqa: E402
from app.models.research_project import ResearchProject  # noqa: E402
from app.models.document import Document  # noqa: E402
