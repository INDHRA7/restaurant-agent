
from backend.app.state.restaurant_state import RestaurantState
from backend.app.agents.llm import llm


def supervisor_node(state: RestaurantState) -> dict:

    messages = state.get("messages", [])

    if not messages:
        return {
            "error": "No user message found.",
            "execution_status": "FAILED",
        }

    system_prompt = """
    You are the Supervisor Agent for a restaurant management system.

    Analyze the latest user message and identify the intent.

    Available agents:
    - booking_agent: table reservations and cancellations
    - food_agent: food search and food orders
    - branch_agent: branch and restaurant operations
    - owner_agent: business insights and reports
    - response_agent: general questions

    Return only one agent name and one intent.

    Format:
    INTENT: <intent>
    NEXT_AGENT: <agent_name>

    """

    response = llm.invoke(
        [
            ("system", system_prompt),
            ("human", str(messages[-1].content)),
        ]
    )

    result = response.content.strip()

    intent = "GENERAL"
    next_agent = "response_agent"

    for line in result.splitlines():
        if line.startswith("INTENT:"):
            intent = line.split(":", 1)[1].strip()

        elif line.startswith("NEXT_AGENT:"):
            next_agent = line.split(":", 1)[1].strip()

    allowed_agents = {
        "booking_agent",
        "food_agent",
        "branch_agent",
        "owner_agent",
        "response_agent",
    }

    if next_agent not in allowed_agents:
        next_agent = "response_agent"
        intent = "GENERAL"

    return {
        "intent": intent,
        "next_agent": next_agent,
        "execution_status": "ROUTING",
    }
