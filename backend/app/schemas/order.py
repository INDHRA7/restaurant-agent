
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
    scheduled_pickup_at: datetime | None = None
    items: list[OrderItemCreate] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def validate_order(self):
        if self.order_type == "TABLE_PREORDER":
            if self.booking_id is None:
                raise ValueError(
                    "booking_id is required for TABLE_PREORDER"
                )
            if self.scheduled_pickup_at is not None:
                raise ValueError(
                    "scheduled_pickup_at is not used for TABLE_PREORDER"
                )

        if self.order_type == "FOOD_ONLY":
            if self.booking_id is not None:
                raise ValueError(
                    "booking_id must be empty for FOOD_ONLY"
                )
            if self.scheduled_pickup_at is None:
                raise ValueError(
                    "scheduled_pickup_at is required for FOOD_ONLY"
                )
            if self.scheduled_pickup_at.tzinfo is None:
                raise ValueError(
                    "scheduled_pickup_at must include timezone"
                )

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
    scheduled_pickup_at: datetime | None
    total_amount: Decimal
    status: str
    payment_status: str
    cancellation_penalty: Decimal
    cancellation_payment_status: str
    cancellation_requested_at: datetime | None
    cancelled_at: datetime | None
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


class OrderCancellationPaymentRequest(BaseModel):
    simulated_result: Literal["SUCCESS", "FAILED"]


class OrderCancellationResponse(BaseModel):
    order_id: int
    status: str
    cancellation_penalty: Decimal
    cancellation_payment_status: str
    message: str
