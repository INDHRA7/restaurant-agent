
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class TableDurationRateCreate(BaseModel):
    duration_minutes: Literal[60, 90, 120]
    charge: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2
    )


class TableDurationRateUpdate(BaseModel):
    charge: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2
    )


class TableDurationRateResponse(BaseModel):
    id: int
    branch_id: int
    duration_minutes: Literal[60, 90, 120]
    charge: Decimal

    model_config = ConfigDict(from_attributes=True)
