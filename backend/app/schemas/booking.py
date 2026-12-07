
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class BookingRequest(BaseModel):
    customer_name: str = Field(
        min_length=1,
        max_length=100
    )

    phone_number: str = Field(
        min_length=10,
        max_length=10,
        pattern=r"^\d{10}$"
    )

    guest_count: int = Field(
        ge=1,
        le=20
    )

    branch_id: int = Field(gt=0)

    table_id: int = Field(gt=0)

    starts_at: datetime

    duration_minutes: Literal[60, 90, 120]


class DemoCancellationPaymentRequest(BaseModel):
    simulated_result: Literal["SUCCESS", "FAILED"]


class BookingResponse(BaseModel):
    id: int
    customer_name: str
    phone_number: str
    guest_count: int

    branch_id: int | None
    table_id: int | None

    starts_at: datetime | None
    ends_at: datetime | None

    duration_minutes: int | None
    duration_charge: Decimal | None

    status: str | None

    cancellation_penalty: Decimal
    cancellation_payment_status: str

    cancelled_at: datetime | None
    cancelled_by_user_id: int | None

    model_config = ConfigDict(from_attributes=True)
