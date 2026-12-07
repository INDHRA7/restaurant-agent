
from pydantic import BaseModel, Field, ConfigDict


class RestaurantTableCreate(BaseModel):
    branch_id: int = Field(gt=0)
    table_number: str = Field(min_length=1, max_length=20)
    capacity: int = Field(gt=0, le=50)


class RestaurantTableUpdate(BaseModel):
    table_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=20
    )
    capacity: int | None = Field(
        default=None,
        gt=0,
        le=50
    )
    is_active: bool | None = None


class RestaurantTableResponse(BaseModel):
    id: int
    branch_id: int
    table_number: str
    capacity: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
