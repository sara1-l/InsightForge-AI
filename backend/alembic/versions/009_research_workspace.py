"""009_research_workspace — Notes, bookmarks, tags, favorites, reading status, activity."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "009_research_workspace"
down_revision: str | None = "008_discovery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_enum(name: str, values: list[str]) -> None:
    joined = ", ".join(f"'{value}'" for value in values)
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {name} AS ENUM ({joined});
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )


def upgrade() -> None:
    _create_enum("note_source_type", ["project", "document", "ai_response"])
    _create_enum("note_format", ["markdown"])
    _create_enum("bookmark_target_type", ["chat_message", "discovery_result", "document", "search_result"])
    _create_enum("favorite_target_type", ["project", "document", "discovery_result"])
    _create_enum("tag_target_type", ["project", "document", "note", "bookmark", "discovery_result"])
    _create_enum("reading_state", ["not_started", "reading", "completed"])
    _create_enum(
        "activity_type",
        [
            "project_created",
            "document_uploaded",
            "document_imported",
            "ai_summary_generated",
            "question_asked",
            "note_created",
            "note_updated",
            "bookmark_created",
            "favorite_added",
            "reading_status_updated",
            "tag_applied",
        ],
    )

    note_source = postgresql.ENUM(name="note_source_type", create_type=False)
    note_format = postgresql.ENUM(name="note_format", create_type=False)
    bookmark_target = postgresql.ENUM(name="bookmark_target_type", create_type=False)
    favorite_target = postgresql.ENUM(name="favorite_target_type", create_type=False)
    tag_target = postgresql.ENUM(name="tag_target_type", create_type=False)
    reading_state = postgresql.ENUM(name="reading_state", create_type=False)
    activity_type = postgresql.ENUM(name="activity_type", create_type=False)

    op.create_table(
        "workspace_notes",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("chat_message_id", sa.UUID(), nullable=True),
        sa.Column("source_type", note_source, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("format", note_format, nullable=False, server_default="markdown"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["chat_message_id"], ["chat_messages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workspace_notes_user_id", "workspace_notes", ["user_id"])
    op.create_index("ix_workspace_notes_project_id", "workspace_notes", ["project_id"])
    op.create_index("ix_workspace_notes_document_id", "workspace_notes", ["document_id"])
    op.create_index("ix_workspace_notes_chat_message_id", "workspace_notes", ["chat_message_id"])

    op.create_table(
        "bookmarks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("target_type", bookmark_target, nullable=False),
        sa.Column("target_id", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("url", sa.String(length=1024), nullable=True),
        sa.Column("snapshot", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bookmarks_user_id", "bookmarks", ["user_id"])
    op.create_index("ix_bookmarks_project_id", "bookmarks", ["project_id"])
    op.create_index("ix_bookmarks_document_id", "bookmarks", ["document_id"])
    op.create_index("ix_bookmarks_target_id", "bookmarks", ["target_id"])

    op.create_table(
        "favorites",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("target_type", favorite_target, nullable=False),
        sa.Column("target_id", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "target_type", "target_id", name="uq_favorites_target"),
    )
    op.create_index("ix_favorites_user_id", "favorites", ["user_id"])
    op.create_index("ix_favorites_project_id", "favorites", ["project_id"])
    op.create_index("ix_favorites_document_id", "favorites", ["document_id"])
    op.create_index("ix_favorites_target_id", "favorites", ["target_id"])

    op.create_table(
        "tags",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("color", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_tags_user_name"),
    )
    op.create_index("ix_tags_user_id", "tags", ["user_id"])

    op.create_table(
        "tag_assignments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("tag_id", sa.UUID(), nullable=False),
        sa.Column("target_type", tag_target, nullable=False),
        sa.Column("target_id", sa.String(length=255), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("note_id", sa.UUID(), nullable=True),
        sa.Column("bookmark_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["note_id"], ["workspace_notes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["bookmark_id"], ["bookmarks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tag_assignments_user_id", "tag_assignments", ["user_id"])
    op.create_index("ix_tag_assignments_tag_id", "tag_assignments", ["tag_id"])
    op.create_index("ix_tag_assignments_target_id", "tag_assignments", ["target_id"])
    op.create_index("ix_tag_assignments_project_id", "tag_assignments", ["project_id"])
    op.create_index("ix_tag_assignments_document_id", "tag_assignments", ["document_id"])
    op.create_index("ix_tag_assignments_note_id", "tag_assignments", ["note_id"])
    op.create_index("ix_tag_assignments_bookmark_id", "tag_assignments", ["bookmark_id"])

    op.create_table(
        "reading_statuses",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("status", reading_state, nullable=False, server_default="not_started"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "document_id", name="uq_reading_status_user_document"),
    )
    op.create_index("ix_reading_statuses_user_id", "reading_statuses", ["user_id"])
    op.create_index("ix_reading_statuses_document_id", "reading_statuses", ["document_id"])

    op.create_table(
        "activity_logs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("activity_type", activity_type, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_activity_logs_user_id", "activity_logs", ["user_id"])
    op.create_index("ix_activity_logs_project_id", "activity_logs", ["project_id"])
    op.create_index("ix_activity_logs_document_id", "activity_logs", ["document_id"])


def downgrade() -> None:
    op.drop_index("ix_activity_logs_document_id", table_name="activity_logs")
    op.drop_index("ix_activity_logs_project_id", table_name="activity_logs")
    op.drop_index("ix_activity_logs_user_id", table_name="activity_logs")
    op.drop_table("activity_logs")

    op.drop_index("ix_reading_statuses_document_id", table_name="reading_statuses")
    op.drop_index("ix_reading_statuses_user_id", table_name="reading_statuses")
    op.drop_table("reading_statuses")

    op.drop_index("ix_tag_assignments_bookmark_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_note_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_document_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_project_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_target_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_tag_id", table_name="tag_assignments")
    op.drop_index("ix_tag_assignments_user_id", table_name="tag_assignments")
    op.drop_table("tag_assignments")

    op.drop_index("ix_tags_user_id", table_name="tags")
    op.drop_table("tags")

    op.drop_index("ix_favorites_target_id", table_name="favorites")
    op.drop_index("ix_favorites_document_id", table_name="favorites")
    op.drop_index("ix_favorites_project_id", table_name="favorites")
    op.drop_index("ix_favorites_user_id", table_name="favorites")
    op.drop_table("favorites")

    op.drop_index("ix_bookmarks_target_id", table_name="bookmarks")
    op.drop_index("ix_bookmarks_document_id", table_name="bookmarks")
    op.drop_index("ix_bookmarks_project_id", table_name="bookmarks")
    op.drop_index("ix_bookmarks_user_id", table_name="bookmarks")
    op.drop_table("bookmarks")

    op.drop_index("ix_workspace_notes_chat_message_id", table_name="workspace_notes")
    op.drop_index("ix_workspace_notes_document_id", table_name="workspace_notes")
    op.drop_index("ix_workspace_notes_project_id", table_name="workspace_notes")
    op.drop_index("ix_workspace_notes_user_id", table_name="workspace_notes")
    op.drop_table("workspace_notes")

    op.execute("DROP TYPE IF EXISTS activity_type")
    op.execute("DROP TYPE IF EXISTS reading_state")
    op.execute("DROP TYPE IF EXISTS tag_target_type")
    op.execute("DROP TYPE IF EXISTS favorite_target_type")
    op.execute("DROP TYPE IF EXISTS bookmark_target_type")
    op.execute("DROP TYPE IF EXISTS note_format")
    op.execute("DROP TYPE IF EXISTS note_source_type")
