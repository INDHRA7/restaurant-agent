
from pydantic import BaseModel, Field


class BranchFoodCreate(BaseModel):
    branch_id: int = Field(gt=0)
    food_id: int = Field(gt=0)
    price: float = Field(gt=0)
    stock_quantity: int = Field(default=0, ge=0)


class BranchFoodUpdate(BaseModel):
    price: float | None = Field(default=None, gt=0)
    stock_quantity: int | None = Field(default=None, ge=0)
    is_available: bool | None = None


class BranchFoodResponse(BaseModel):
    id: int
    branch_id: int
    food_id: int
    price: float
    stock_quantity: int
    is_available: bool

    model_config = {"from_attributes": True}

class BranchFoodDetailResponse(BaseModel):
    id: int
    branch_id: int
    food_id: int
    food_name: str
    description: str | None
    category: str
    price: float
    stock_quantity: int
    is_available: bool
    food_is_active: bool

class CustomerMenuResponse(BaseModel):
    food_id: int
    food_name: str
    description: str | None
    category: str
    price: float
    is_available: bool