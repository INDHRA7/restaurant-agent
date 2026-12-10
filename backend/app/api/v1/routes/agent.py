
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session

from database.session import get_db

from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.models.conversation import Conversation
from backend.app.schemas.conversation import (
    AgentChatRequest,
    AgentChatResponse,
)


router = APIRouter(
    prefix="/agent",
    tags=["Restaurant Agent"],
)


@router.post(
    "/chat",
    response_model=AgentChatResponse,
    status_code=status.HTTP_200_OK,
)
def chat_with_agent(
    payload: AgentChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    graph = getattr(
        request.app.state,
        "restaurant_graph",
        None,
    )

    if graph is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Restaurant agent is not initialized.",
        )

    # Create a new conversation or verify ownership
    if payload.thread_id is None:

        thread_id = str(uuid4())

        conversation = Conversation(
            thread_id=thread_id,
            user_id=current_user.id,
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    else:

        thread_id = str(payload.thread_id)

        conversation = db.query(Conversation).filter(
            Conversation.thread_id == thread_id,
            Conversation.user_id == current_user.id,
        ).first()

        if conversation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

    # Generate execution metadata
    trace_id = str(uuid4())
    execution_id = str(uuid4())

    initial_state = {
        "messages": [
            HumanMessage(content=payload.message)
        ],
        "user_id": current_user.id,
        "user_role": current_user.role,
        "branch_id": current_user.branch_id,
        "thread_id": thread_id,
        "trace_id": trace_id,
        "execution_id": execution_id,
        "metadata": {
            "actor_id": current_user.id,
            "actor_role": current_user.role,
            "thread_id": thread_id,
            "trace_id": trace_id,
            "execution_id": execution_id,
        },
    }

    graph_config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    try:

        result = graph.invoke(
            initial_state,
            config=graph_config,
        )

        conversation.updated_at = datetime.now(timezone.utc)
        db.commit()

        return AgentChatResponse(
            thread_id=thread_id,
            intent=result.get("intent"),
            execution_status=result.get(
                "execution_status",
                "UNKNOWN",
            ),
            response=result.get(
                "response",
                "I could not generate a response.",
            ),
            agent_result=result.get("agent_result"),
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent request could not be processed. Please try again.",
        )
