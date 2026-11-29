"""FastAPI application entrypoint for ChoreSync."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import chores, stats, users

OPENAPI_TAGS = [
    {
        "name": "Users & Groups",
        "description": "Manage household users, roommate groups, and group memberships.",
    },
    {
        "name": "Chores",
        "description": "Create standalone or composite sub-chores, inspect aggregated points, and record completions.",
    },
    {
        "name": "Leaderboard",
        "description": "Rank group members using pluggable contribution scoring strategies.",
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema on application startup."""
    init_db()
    yield


app = FastAPI(
    title="ChoreSync API",
    version="0.1.0",
    description="Collaborative household chore tracking API with Composite sub-chore aggregation.",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

app.include_router(users.router)
app.include_router(chores.router)
app.include_router(stats.router)
