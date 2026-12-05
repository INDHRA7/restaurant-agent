from pydantic import BaseModel, Field


class FoodCreate(BaseModel):
    food_name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    category: str = Field(min_length=2, max_length=50)


class FoodUpdate(BaseModel):
    food_name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, min_length=2, max_length=50)


class FoodResponse(BaseModel):
    id: int
    food_name: str
    description: str | None
    category: str
    is_active: bool

    model_config = {"from_attributes": True}


