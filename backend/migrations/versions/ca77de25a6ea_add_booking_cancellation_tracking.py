
"""add booking cancellation tracking

Revision ID: ca77de25a6ea
Revises: 5a94efda3e37
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'ca77de25a6ea'
down_revision: Union[str, Sequence[str], None] = '5a94efda3e37'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'bookings',
        sa.Column(
            'cancellation_penalty',
            sa.Numeric(10, 2),
            nullable=False,
            server_default='0.00'
        )
    )

    op.add_column(
        'bookings',
        sa.Column(
            'cancellation_payment_status',
            sa.String(20),
            nullable=False,
            server_default='NOT_REQUIRED'
        )
    )

    op.add_column(
        'bookings',
        sa.Column(
            'cancelled_at',
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.add_column(
        'bookings',
        sa.Column(
            'cancelled_by_user_id',
            sa.Integer(),
            nullable=True
        )
    )

    op.alter_column(
        'bookings',
        'status',
        existing_type=sa.VARCHAR(length=20),
        type_=sa.String(length=30),
        existing_nullable=True
    )

    op.create_foreign_key(
        'fk_bookings_cancelled_by_user_id_users',
        'bookings',
        'users',
        ['cancelled_by_user_id'],
        ['id']
    )

    op.alter_column(
        'bookings',
        'cancellation_penalty',
        server_default=None
    )

    op.alter_column(
        'bookings',
        'cancellation_payment_status',
        server_default=None
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_bookings_cancelled_by_user_id_users',
        'bookings',
        type_='foreignkey'
    )

    op.alter_column(
        'bookings',
        'status',
        existing_type=sa.String(length=30),
        type_=sa.VARCHAR(length=20),
        existing_nullable=True
    )

    op.drop_column('bookings', 'cancelled_by_user_id')
    op.drop_column('bookings', 'cancelled_at')
    op.drop_column('bookings', 'cancellation_payment_status')
    op.drop_column('bookings', 'cancellation_penalty')
