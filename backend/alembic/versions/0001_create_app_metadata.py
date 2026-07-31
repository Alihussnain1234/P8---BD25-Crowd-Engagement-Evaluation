"""create app metadata table

Revision ID: 0001_create_app_metadata
Revises:
Create Date: 2026-07-30
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0001_create_app_metadata"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_metadata",
        sa.Column("key", sa.String(length=80), primary_key=True),
        sa.Column("value", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_app_metadata_created_at", "app_metadata", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_app_metadata_created_at", table_name="app_metadata")
    op.drop_table("app_metadata")
