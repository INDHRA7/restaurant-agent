
from langgraph.graph import END, START, StateGraph

from backend.app.state.restaurant_state import RestaurantState
from backend.app.agents.supervisor_node import supervisor_node
from backend.app.agents.booking_extraction_node import booking_extraction_node
from backend.app.agents.booking_node import booking_node
from backend.app.core.checkpointer import init_checkpointer


def route_after_supervisor(state: RestaurantState) -> str:
    booking_step = state.get("booking_step")
    intent = state.get("intent")

    if booking_step in {"COLLECTING_DETAILS", "AWAITING_CONFIRMATION"}:
        return "booking_extraction_node"

    if booking_step == "COMPLETED" and intent in {"confirm", "confirmation"}:
        return "response_agent"

    if state.get("next_agent") == "booking_agent":
        return "booking_extraction_node"

    return "response_agent"


def route_after_extraction(state: RestaurantState) -> str:
    if state.get("booking_confirmed") is True:
        return "booking_agent"
    return "end"


def response_node(state: RestaurantState) -> dict:
    agent_result = state.get("agent_result")

    if (
        state.get("booking_step") == "COMPLETED"
        and isinstance(agent_result, dict)
        and agent_result.get("booking_id") is not None
    ):
        booking_id = agent_result["booking_id"]

        return {
            "execution_status": "COMPLETED",
            "agent_result": agent_result,
            "response": (
                "Your table booking has already been confirmed. "
                f"Your booking ID is {booking_id}."
            ),
        }

    return {
        "execution_status": "UNAVAILABLE",
        "response": (
            "Currently, I can process table booking requests. "
            "Other restaurant assistant capabilities are still under development."
        ),
    }


def build_restaurant_graph(checkpointer=None):
    if checkpointer is None:
        checkpointer = init_checkpointer()

    graph = StateGraph(RestaurantState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("booking_extraction_node", booking_extraction_node)
    graph.add_node("booking_agent", booking_node)
    graph.add_node("response_agent", response_node)

    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "booking_extraction_node": "booking_extraction_node",
            "response_agent": "response_agent",
        },
    )

    graph.add_conditional_edges(
        "booking_extraction_node",
        route_after_extraction,
        {
            "booking_agent": "booking_agent",
            "end": END,
        },
    )

    graph.add_edge("booking_agent", END)
    graph.add_edge("response_agent", END)

    return graph.compile(checkpointer=checkpointer)
