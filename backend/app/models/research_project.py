import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ProjectStatus(str, enum.Enum):
    active = "active"
    archived = "archived"


class ResearchProject(Base):
    __tablename__ = "research_projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status"),
        default=ProjectStatus.active,
        nullable=False,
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

    user: Mapped["User"] = relationship("User", back_populates="research_projects")
    documents: Mapped[list["Document"]] = relationship(
        "Document", back_populates="project", cascade="all, delete-orphan"
    )
    intelligence: Mapped["ProjectIntelligence | None"] = relationship(
        "ProjectIntelligence", back_populates="project", cascade="all, delete-orphan", uselist=False
    )
    discovery_imports: Mapped[list["DiscoveryImport"]] = relationship(
        "DiscoveryImport", back_populates="project", cascade="all, delete-orphan"
    )
    notes: Mapped[list["WorkspaceNote"]] = relationship(
        "WorkspaceNote", back_populates="project", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[list["Bookmark"]] = relationship(
        "Bookmark", back_populates="project", cascade="all, delete-orphan"
    )
    favorites: Mapped[list["Favorite"]] = relationship(
        "Favorite", back_populates="project", cascade="all, delete-orphan"
    )
    tag_assignments: Mapped[list["TagAssignment"]] = relationship(
        "TagAssignment", back_populates="project", cascade="all, delete-orphan"
    )
    activity_logs: Mapped[list["ActivityLog"]] = relationship(
        "ActivityLog", back_populates="project", cascade="all, delete-orphan"
    )


from app.models.workspace import ActivityLog, Bookmark, Favorite, TagAssignment, WorkspaceNote  # noqa: E402
from app.models.discovery import DiscoveryImport  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.document import Document  # noqa: E402
from app.models.project_intelligence import ProjectIntelligence  # noqa: E402
