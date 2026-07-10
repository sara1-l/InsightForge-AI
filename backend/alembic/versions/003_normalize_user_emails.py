"""Normalize user emails to lowercase

Revision ID: 003_normalize_user_emails
Revises: 002_document_intelligence
Create Date: 2026-06-21

"""
from collections.abc import Sequence

from alembic import op

revision: str = "003_normalize_user_emails"
down_revision: str | None = "002_document_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE users SET email = LOWER(TRIM(email)) WHERE email <> LOWER(TRIM(email))")


def downgrade() -> None:
    pass
