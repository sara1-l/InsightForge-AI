"""011_research_agent — Autonomous AI research agent sessions and steps."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "011_research_agent"
down_revision: str | None = "010_research_reports"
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
        "research_mode",
        [
            "quick_answer",
            "deep_research",
            "literature_review",
            "survey_mode",
            "compare_mode",
            "learning_mode",
            "beginner_mode",
        ],
    )
    _create_enum(
        "agent_status",
        ["pending", "planning", "executing", "completed", "failed", "cancelled"],
    )
    _create_enum(
        "agent_step_status",
        ["pending", "running", "completed", "failed", "skipped"],
    )

    op.execute(
        """
        DO $$ BEGIN
            ALTER TYPE activity_type ADD VALUE IF NOT EXISTS 'agent_run_started';
            ALTER TYPE activity_type ADD VALUE IF NOT EXISTS 'agent_run_completed';
        EXCEPTION WHEN others THEN NULL;
        END $$;
        """
    )

    research_mode = postgresql.ENUM(name="research_mode", create_type=False)
    agent_status = postgresql.ENUM(name="agent_status", create_type=False)
    step_status = postgresql.ENUM(name="agent_step_status", create_type=False)

    op.create_table(
        "agent_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("research_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("research_mode", research_mode, nullable=False, server_default="deep_research"),
        sa.Column("status", agent_status, nullable=False, server_default="pending"),
        sa.Column("plan", postgresql.JSONB(), nullable=True),
        sa.Column("memory", postgresql.JSONB(), nullable=True),
        sa.Column("document_ids", postgresql.JSONB(), nullable=True),
        sa.Column("final_output", postgresql.JSONB(), nullable=True),
        sa.Column("tools_used", postgresql.JSONB(), nullable=True),
        sa.Column("documents_used", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_agent_sessions_user_id", "agent_sessions", ["user_id"])
    op.create_index("ix_agent_sessions_project_id", "agent_sessions", ["project_id"])
    op.create_index("ix_agent_sessions_status", "agent_sessions", ["status"])

    op.create_table(
        "agent_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("agent_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("step_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("tool_name", sa.String(64), nullable=False),
        sa.Column("status", step_status, nullable=False, server_default="pending"),
        sa.Column("input_data", postgresql.JSONB(), nullable=True),
        sa.Column("output_data", postgresql.JSONB(), nullable=True),
        sa.Column("documents_used", postgresql.JSONB(), nullable=True),
        sa.Column("progress_message", sa.String(255), nullable=True),
        sa.Column("artifact_type", sa.String(64), nullable=True),
        sa.Column("artifact_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_agent_steps_session_id", "agent_steps", ["session_id"])


def downgrade() -> None:
    op.drop_table("agent_steps")
    op.drop_table("agent_sessions")
    for name in ("agent_step_status", "agent_status", "research_mode"):
        op.execute(f"DROP TYPE IF EXISTS {name}")
