"""010_research_reports — AI-generated research reports with version history."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "010_research_reports"
down_revision: str | None = "009_research_workspace"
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
    _create_enum(
        "report_type",
        [
            "literature_review",
            "project_report",
            "research_gap",
            "comparison",
            "study_material",
            "presentation",
        ],
    )
    _create_enum("citation_style", ["ieee", "apa", "mla", "chicago"])
    _create_enum(
        "writing_style",
        [
            "academic",
            "technical",
            "beginner_friendly",
            "business",
            "executive_summary",
            "bullet_format",
        ],
    )
    _create_enum("report_status", ["pending", "generating", "completed", "failed"])

    op.execute(
        """
        DO $$ BEGIN
            ALTER TYPE activity_type ADD VALUE IF NOT EXISTS 'report_generated';
            ALTER TYPE activity_type ADD VALUE IF NOT EXISTS 'report_updated';
        EXCEPTION WHEN others THEN NULL;
        END $$;
        """
    )

    report_type = postgresql.ENUM(name="report_type", create_type=False)
    citation_style = postgresql.ENUM(name="citation_style", create_type=False)
    writing_style = postgresql.ENUM(name="writing_style", create_type=False)
    report_status = postgresql.ENUM(name="report_status", create_type=False)

    op.create_table(
        "research_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("research_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("report_type", report_type, nullable=False),
        sa.Column("citation_style", citation_style, nullable=False, server_default="ieee"),
        sa.Column("writing_style", writing_style, nullable=False, server_default="academic"),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("document_ids", postgresql.JSONB(), nullable=True),
        sa.Column("status", report_status, nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("current_version_number", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_research_reports_user_id", "research_reports", ["user_id"])
    op.create_index("ix_research_reports_project_id", "research_reports", ["project_id"])
    op.create_index("ix_research_reports_report_type", "research_reports", ["report_type"])
    op.create_index("ix_research_reports_status", "research_reports", ["status"])

    op.create_table(
        "research_report_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("research_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        sa.Column("edited_content", postgresql.JSONB(), nullable=True),
        sa.Column("quality_report", postgresql.JSONB(), nullable=True),
        sa.Column("generation_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_research_report_versions_report_id", "research_report_versions", ["report_id"])


def downgrade() -> None:
    op.drop_table("research_report_versions")
    op.drop_table("research_reports")
    for name in ("report_status", "writing_style", "citation_style", "report_type"):
        op.execute(f"DROP TYPE IF EXISTS {name}")
