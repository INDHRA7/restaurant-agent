
"""add customer id to bookings

Revision ID: 5a94efda3e37
Revises: fe473680f212
Create Date: 2026-12-07 15:47:29.766695

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '5a94efda3e37'
down_revision: Union[str, Sequence[str], None] = 'fe473680f212'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.add_column(
        'bookings',
        sa.Column(
            'customer_id',
            sa.Integer(),
            nullable=True
        )
    )

    op.create_index(
        'ix_bookings_customer_id',
        'bookings',
        ['customer_id'],
        unique=False
    )

    op.create_foreign_key(
        'fk_bookings_customer_id_users',
        'bookings',
        'users',
        ['customer_id'],
        ['id']
    )


def downgrade() -> None:

    op.drop_constraint(
        'fk_bookings_customer_id_users',
        'bookings',
        type_='foreignkey'
    )

    op.drop_index(
        'ix_bookings_customer_id',
        table_name='bookings'
    )

    op.drop_column(
        'bookings',
        'customer_id'
    )
