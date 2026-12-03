from pydantic import BaseModel, Field


class BranchCreate(BaseModel):
    branch_name: str = Field(min_length=2, max_length=100)
    address: str = Field(min_length=5, max_length=255)
    city: str = Field(min_length=2, max_length=100)

class BranchUpdate(BaseModel):
    branch_name: str | None = Field(
        default=None, min_length=2, max_length=100
    )
    address: str | None = Field(
        default=None, min_length=5, max_length=255
    )
    city: str | None = Field(
        default=None, min_length=2, max_length=100
    )