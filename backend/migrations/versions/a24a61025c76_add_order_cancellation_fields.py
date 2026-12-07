
"""add order cancellation fields

Revision ID: a24a61025c76
Revises: f112fe2a81e7
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a24a61025c76"
down_revision: Union[str, Sequence[str], None] = "f112fe2a81e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column(
            "scheduled_pickup_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.add_column(
        "orders",
        sa.Column(
            "cancellation_penalty",
            sa.Numeric(10, 2),
            nullable=False,
            server_default=sa.text("0.00")
        )
    )

    op.add_column(
        "orders",
        sa.Column(
            "cancellation_payment_status",
            sa.String(20),
            nullable=False,
            server_default=sa.text("'NOT_REQUIRED'")
        )
    )

    op.add_column(
        "orders",
        sa.Column(
            "cancellation_requested_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.add_column(
        "orders",
        sa.Column(
            "cancelled_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.alter_column(
        "orders",
        "status",
        existing_type=sa.VARCHAR(length=30),
        type_=sa.String(length=40),
        existing_nullable=False
    )

    op.alter_column(
        "orders",
        "cancellation_penalty",
        server_default=None
    )

    op.alter_column(
        "orders",
        "cancellation_payment_status",
        server_default=None
    )


def downgrade() -> None:
    op.alter_column(
        "orders",
        "status",
        existing_type=sa.String(length=40),
        type_=sa.VARCHAR(length=30),
        existing_nullable=False
    )

    op.drop_column("orders", "cancelled_at")
    op.drop_column("orders", "cancellation_requested_at")
    op.drop_column("orders", "cancellation_payment_status")
    op.drop_column("orders", "cancellation_penalty")
    op.drop_column("orders", "scheduled_pickup_at")
