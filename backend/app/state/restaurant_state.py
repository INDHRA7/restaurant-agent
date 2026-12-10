
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class RestaurantState(TypedDict, total=False):


    messages: Annotated[list[AnyMessage], add_messages]


    user_id: int
    user_role: Literal["CUSTOMER", "MANAGER", "OWNER"]
    branch_id: int | None


    thread_id: str
    trace_id: str
    execution_id: str


    intent: str
    next_agent: str
    execution_status: str


    agent_result: dict[str, Any]
    response: str
    error: str | None


    requires_approval: bool
    approval_status: str
    approval_data: dict[str, Any]


    metadata: dict[str, Any]


    booking_data: dict[str, Any]
    missing_fields: list[str]
    booking_step: str
    booking_confirmed: bool
