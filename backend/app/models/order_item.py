
from decimal import Decimal

from sqlalchemy import (
    Integer,
    ForeignKey,
    Numeric,
    String,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class OrderItem(Base):
    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_order_items_quantity_positive"
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_order_items_unit_price_nonnegative"
        ),
        CheckConstraint(
            "subtotal >= 0",
            name="ck_order_items_subtotal_nonnegative"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True
    )

    branch_food_id: Mapped[int] = mapped_column(
        ForeignKey("branch_foods.id"),
        nullable=False
    )

    food_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )
