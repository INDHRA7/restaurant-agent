
"""create conversations table

Revision ID: 4adca950d4e0
Revises: a24a61025c76
Create Date: 2026-12-08 22:21:40.342101
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4adca950d4e0"
down_revision: Union[str, Sequence[str], None] = "a24a61025c76"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create conversations table."""

    op.create_table(
        "conversations",

        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            index=True,
        ),

        sa.Column(
            "thread_id",
            sa.String(length=36),
            nullable=False,
            unique=True,
            index=True,
        ),

        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Drop conversations table."""

    op.drop_table("conversations")
