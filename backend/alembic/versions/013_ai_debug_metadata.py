"""013_ai_debug_metadata — pipeline debug metadata on AI traces."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "013_ai_debug_metadata"
down_revision: str | None = "012_ai_trust_traces"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "ai_response_traces",
        sa.Column(
            "debug_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("ai_response_traces", "debug_metadata")
