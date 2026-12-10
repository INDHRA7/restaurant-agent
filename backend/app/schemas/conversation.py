
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class AgentChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
    )

    thread_id: UUID | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value


class AgentChatResponse(BaseModel):
    thread_id: str
    intent: str | None = None
    execution_status: str
    response: str
    agent_result: dict[str, Any] | None = None
