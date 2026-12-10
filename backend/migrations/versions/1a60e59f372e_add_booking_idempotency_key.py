
"""add booking idempotency key

Revision ID: 1a60e59f372e
Revises: 4adca950d4e0
Create Date: 2026-12-10 15:47:52.178983

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1a60e59f372e"
down_revision: Union[str, Sequence[str], None] = "4adca950d4e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "bookings",
        sa.Column("idempotency_key", sa.String(length=36), nullable=True),
    )
    op.create_index(
        "ix_bookings_idempotency_key",
        "bookings",
        ["idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_bookings_idempotency_key",
        table_name="bookings",
    )
    op.drop_column("bookings", "idempotency_key")
