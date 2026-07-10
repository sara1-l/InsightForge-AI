"""Document intelligence: extracted text, tables, logs, status enum update."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_document_intelligence"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

processing_event_type = postgresql.ENUM(
    "upload_started",
    "extraction_started",
    "extraction_completed",
    "ocr_triggered",
    "ocr_completed",
    "table_extraction_completed",
    "processing_completed",
    "processing_failed",
    name="processing_event_type",
    create_type=False,
)


def upgrade() -> None:
    # New enum labels must be committed before use (PostgreSQL requirement)
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE document_status ADD VALUE IF NOT EXISTS 'completed'")

    op.execute("UPDATE documents SET status = 'pending' WHERE status::text = 'uploaded'")
    op.execute("UPDATE documents SET status = 'completed' WHERE status::text = 'ready'")

    op.add_column("documents", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column(
        "documents",
        sa.Column(
            "tables_data",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column("documents", sa.Column("error_message", sa.Text(), nullable=True))

    processing_event_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "document_processing_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", processing_event_type, nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "details",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_document_processing_logs_document_id",
        "document_processing_logs",
        ["document_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_document_processing_logs_document_id", table_name="document_processing_logs")
    op.drop_table("document_processing_logs")
    op.drop_column("documents", "error_message")
    op.drop_column("documents", "tables_data")
    op.drop_column("documents", "extracted_text")
    op.execute("UPDATE documents SET status = 'uploaded' WHERE status::text = 'pending'")
    op.execute("UPDATE documents SET status = 'ready' WHERE status::text = 'completed'")
    processing_event_type.drop(op.get_bind(), checkfirst=True)
