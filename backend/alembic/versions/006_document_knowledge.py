"""Document AI knowledge extraction storage."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "006_document_knowledge"
down_revision: str | None = "005_chat_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

knowledge_status = postgresql.ENUM(
    "pending", "processing", "completed", "failed", name="knowledge_status", create_type=False
)

KNOWLEDGE_EVENT_VALUES = (
    "knowledge_extraction_started",
    "knowledge_extraction_completed",
    "knowledge_extraction_failed",
)


def upgrade() -> None:
    op.execute(
        """
        DO $$ BEGIN
            CREATE TYPE knowledge_status AS ENUM ('pending', 'processing', 'completed', 'failed');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )

    with op.get_context().autocommit_block():
        for value in KNOWLEDGE_EVENT_VALUES:
            op.execute(f"ALTER TYPE processing_event_type ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        "document_knowledge",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("status", knowledge_status, nullable=False),
        sa.Column("confidence", sa.String(length=16), nullable=True),
        sa.Column("low_confidence", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("knowledge_data", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id"),
    )
    op.create_index("ix_document_knowledge_document_id", "document_knowledge", ["document_id"])


def downgrade() -> None:
    op.drop_index("ix_document_knowledge_document_id", table_name="document_knowledge")
    op.drop_table("document_knowledge")
    op.execute("DROP TYPE IF EXISTS knowledge_status")
