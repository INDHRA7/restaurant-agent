
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.v1.routes.branch import router as branch_router
from backend.app.api.v1.routes.auth import router as auth_router
from backend.app.api.v1.routes.booking import router as booking_router
from backend.app.api.v1.routes.food import router as food_router
from backend.app.api.v1.routes.branch_food import router as branch_food_router
from backend.app.api.v1.routes.restaurant_table import router as restaurant_table_router
from backend.app.api.v1.routes.table_duration_rate import router as table_duration_rate_router
from backend.app.api.v1.routes.order import router as order_router
from backend.app.api.v1.routes.agent import router as agent_router

from backend.app.agents.restaurant_graph import build_restaurant_graph
from backend.app.core.checkpointer import (
    init_checkpointer,
    close_checkpointer,
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    try:
        checkpointer = init_checkpointer()

        app.state.restaurant_graph = build_restaurant_graph(
            checkpointer=checkpointer
        )

        yield

    finally:
        close_checkpointer()


app = FastAPI(lifespan=lifespan)


app.include_router(booking_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(branch_router, prefix="/api/v1")
app.include_router(food_router, prefix="/api/v1")
app.include_router(branch_food_router, prefix="/api/v1")
app.include_router(restaurant_table_router, prefix="/api/v1")
app.include_router(table_duration_rate_router, prefix="/api/v1")
app.include_router(order_router, prefix="/api/v1")
app.include_router(agent_router, prefix="/api/v1")


@app.get("/")
def book():
    return "your mother fucker I am back :)"


@app.get("/health")
def health():
    health_status = {
        "status": "running",
        "message": "hello world !",
        "service": "restaurant-agent",
    }

    return health_status
