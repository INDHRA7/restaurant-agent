
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Integer,
    Numeric,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class TableDurationRate(Base):
    __tablename__ = "table_duration_rates"

    __table_args__ = (
        UniqueConstraint(
            "branch_id",
            "duration_minutes",
            name="uq_branch_duration_rate"
        ),
        CheckConstraint(
            "duration_minutes IN (60, 90, 120)",
            name="ck_allowed_duration"
        ),
        CheckConstraint(
            "charge >= 0",
            name="ck_non_negative_charge"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id"),
        nullable=False,
        index=True
    )

    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    charge: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
