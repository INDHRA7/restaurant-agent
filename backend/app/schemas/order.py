
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class OrderItemCreate(BaseModel):
    branch_food_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class OrderCreate(BaseModel):
    branch_id: int = Field(gt=0)
    order_type: Literal["FOOD_ONLY", "TABLE_PREORDER"]
    booking_id: int | None = Field(default=None, gt=0)
    items: list[OrderItemCreate] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def validate_booking(self):
        if self.order_type == "TABLE_PREORDER" and self.booking_id is None:
            raise ValueError("booking_id is required for TABLE_PREORDER")

        if self.order_type == "FOOD_ONLY" and self.booking_id is not None:
            raise ValueError("booking_id must be empty for FOOD_ONLY")

        ids = [item.branch_food_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate food items are not allowed")

        return self


class OrderItemResponse(BaseModel):
    id: int
    branch_food_id: int
    food_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    branch_id: int
    booking_id: int | None
    order_type: str
    total_amount: Decimal
    status: str
    payment_status: str
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = {"from_attributes": True}


class DemoPaymentRequest(BaseModel):
    simulated_result: Literal["SUCCESS", "FAILED"]


class DemoPaymentResponse(BaseModel):
    order_id: int
    total_amount: Decimal
    status: str
    payment_status: str
    message: str
