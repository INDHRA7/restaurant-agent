
"""add reservation details to bookings

Revision ID: fe473680f212
Revises: 7e82d479ba52
Create Date: 2026-12-07 15:20:06.675604

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'fe473680f212'
down_revision: Union[str, Sequence[str], None] = '7e82d479ba52'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'bookings',
        sa.Column('branch_id', sa.Integer(), nullable=True)
    )

    op.add_column(
        'bookings',
        sa.Column('table_id', sa.Integer(), nullable=True)
    )

    op.add_column(
        'bookings',
        sa.Column('starts_at', sa.DateTime(timezone=True), nullable=True)
    )

    op.add_column(
        'bookings',
        sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True)
    )

    op.add_column(
        'bookings',
        sa.Column('duration_minutes', sa.Integer(), nullable=True)
    )

    op.add_column(
        'bookings',
        sa.Column(
            'duration_charge',
            sa.Numeric(precision=10, scale=2),
            nullable=True
        )
    )

    op.add_column(
        'bookings',
        sa.Column('status', sa.String(length=20), nullable=True)
    )

    op.create_index(
        op.f('ix_bookings_branch_id'),
        'bookings',
        ['branch_id'],
        unique=False
    )

    op.create_index(
        op.f('ix_bookings_table_id'),
        'bookings',
        ['table_id'],
        unique=False
    )

    op.create_foreign_key(
        'fk_bookings_branch_id_branches',
        'bookings',
        'branches',
        ['branch_id'],
        ['id']
    )

    op.create_foreign_key(
        'fk_bookings_table_id_restaurant_tables',
        'bookings',
        'restaurant_tables',
        ['table_id'],
        ['id']
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_bookings_table_id_restaurant_tables',
        'bookings',
        type_='foreignkey'
    )

    op.drop_constraint(
        'fk_bookings_branch_id_branches',
        'bookings',
        type_='foreignkey'
    )

    op.drop_index(
        op.f('ix_bookings_table_id'),
        table_name='bookings'
    )

    op.drop_index(
        op.f('ix_bookings_branch_id'),
        table_name='bookings'
    )

    op.drop_column('bookings', 'status')
    op.drop_column('bookings', 'duration_charge')
    op.drop_column('bookings', 'duration_minutes')
    op.drop_column('bookings', 'ends_at')
    op.drop_column('bookings', 'starts_at')
    op.drop_column('bookings', 'table_id')
    op.drop_column('bookings', 'branch_id')
