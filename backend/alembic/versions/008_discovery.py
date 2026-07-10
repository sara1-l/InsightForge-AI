"""008_discovery — Research discovery search history and imports."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "008_discovery"
down_revision: str | None = "007_project_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

import_status = postgresql.ENUM(
    "pending", "downloading", "processing", "completed", "failed",
    name="discovery_import_status",
    create_type=False,
)


def upgrade() -> None:
    op.execute(
        """
        DO $$ BEGIN
            CREATE TYPE discovery_import_status AS ENUM (
                'pending', 'downloading', 'processing', 'completed', 'failed'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )

    op.create_table(
        "discovery_searches",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("topic", sa.String(length=512), nullable=False),
        sa.Column("query", sa.String(length=512), nullable=False),
        sa.Column("filters", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("results", postgresql.JSONB(), server_default="[]", nullable=False),
        sa.Column("overview", postgresql.JSONB(), nullable=True),
        sa.Column("related_topics", postgresql.JSONB(), nullable=True),
        sa.Column("is_favorite", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_discovery_searches_user_id", "discovery_searches", ["user_id"])

    op.create_table(
        "discovery_imports",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("search_id", sa.UUID(), nullable=True),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("external_id", sa.String(length=256), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("status", import_status, nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("result_snapshot", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["search_id"], ["discovery_searches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["research_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_discovery_imports_user_id", "discovery_imports", ["user_id"])
    op.create_index("ix_discovery_imports_search_id", "discovery_imports", ["search_id"])
    op.create_index("ix_discovery_imports_project_id", "discovery_imports", ["project_id"])
    op.create_index("ix_discovery_imports_document_id", "discovery_imports", ["document_id"])


def downgrade() -> None:
    op.drop_index("ix_discovery_imports_document_id", table_name="discovery_imports")
    op.drop_index("ix_discovery_imports_project_id", table_name="discovery_imports")
    op.drop_index("ix_discovery_imports_search_id", table_name="discovery_imports")
    op.drop_index("ix_discovery_imports_user_id", table_name="discovery_imports")
    op.drop_table("discovery_imports")
    op.drop_index("ix_discovery_searches_user_id", table_name="discovery_searches")
    op.drop_table("discovery_searches")
    op.execute("DROP TYPE IF EXISTS discovery_import_status")
