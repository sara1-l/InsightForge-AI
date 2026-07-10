"""012_ai_trust_traces — AI trust trace infrastructure."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "012_ai_trust_traces"
down_revision: str | None = "011_research_agent"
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
    _create_enum("ai_surface", ["chat", "agent", "report", "discovery"])
    ai_surface = postgresql.ENUM(name="ai_surface", create_type=False)

    op.create_table(
        "ai_response_traces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=True),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=True),
        sa.Column("chat_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=True),
        sa.Column("chat_message_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=True),
        sa.Column("agent_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agent_sessions.id", ondelete="CASCADE"), nullable=True),
        sa.Column("report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("research_reports.id", ondelete="CASCADE"), nullable=True),
        sa.Column("surface", ai_surface, nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("final_answer", sa.Text(), nullable=False),
        sa.Column("llm_provider", sa.String(length=64), nullable=True),
        sa.Column("llm_model", sa.String(length=255), nullable=True),
        sa.Column("embedding_model", sa.String(length=255), nullable=True),
        sa.Column("retrieval_ms", sa.Numeric(12, 2), nullable=True),
        sa.Column("llm_ms", sa.Numeric(12, 2), nullable=True),
        sa.Column("total_ms", sa.Numeric(12, 2), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("estimated_cost_usd", sa.Numeric(12, 6), nullable=True),
        sa.Column("confidence_score", sa.Numeric(8, 6), nullable=True),
        sa.Column("evidence_strength_score", sa.Numeric(8, 6), nullable=True),
        sa.Column("citation_coverage_score", sa.Numeric(8, 6), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_ai_response_traces_user_id", "ai_response_traces", ["user_id"])
    op.create_index("ix_ai_response_traces_project_id", "ai_response_traces", ["project_id"])
    op.create_index("ix_ai_response_traces_document_id", "ai_response_traces", ["document_id"])
    op.create_index("ix_ai_response_traces_chat_session_id", "ai_response_traces", ["chat_session_id"])
    op.create_index("ix_ai_response_traces_chat_message_id", "ai_response_traces", ["chat_message_id"], unique=True)
    op.create_index("ix_ai_response_traces_agent_session_id", "ai_response_traces", ["agent_session_id"])
    op.create_index("ix_ai_response_traces_report_id", "ai_response_traces", ["report_id"])
    op.create_index("ix_ai_response_traces_surface", "ai_response_traces", ["surface"])
    op.create_index("ix_ai_response_traces_created_at", "ai_response_traces", ["created_at"])

    op.create_table(
        "ai_retrieval_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("trace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai_response_traces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=True),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("document_chunks.id", ondelete="CASCADE"), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("retrieved_rank", sa.Integer(), nullable=False),
        sa.Column("similarity_score", sa.Numeric(8, 6), nullable=True),
        sa.Column("similarity_percent", sa.Numeric(8, 3), nullable=True),
        sa.Column("chunk_length", sa.Integer(), nullable=True),
        sa.Column("used_in_prompt", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("used_in_final_citation", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("highlighted_passage", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
    )
    op.create_index("ix_ai_retrieval_chunks_trace_id", "ai_retrieval_chunks", ["trace_id"])
    op.create_index("ix_ai_retrieval_chunks_document_id", "ai_retrieval_chunks", ["document_id"])
    op.create_index("ix_ai_retrieval_chunks_chunk_id", "ai_retrieval_chunks", ["chunk_id"])
    op.create_index("ix_ai_retrieval_chunks_retrieved_rank", "ai_retrieval_chunks", ["retrieved_rank"])


def downgrade() -> None:
    op.drop_table("ai_retrieval_chunks")
    op.drop_table("ai_response_traces")
    op.execute("DROP TYPE IF EXISTS ai_surface")
