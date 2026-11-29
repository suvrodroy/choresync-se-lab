"""FastAPI application entrypoint for ChoreSync."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.database import init_db
from app.routers import activity, chores, stats, users, web
from app.seed import seed_demo_data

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
    {
        "name": "Activity",
        "description": "Inspect group activity feeds and dependent chore unlock notifications.",
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and seed demo data on application startup."""
    init_db()
    seed_demo_data()
    yield


app = FastAPI(
    title="ChoreSync API",
    version="0.1.0",
    description="Collaborative household chore tracking API with Composite sub-chore aggregation.",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "choresync-dev-secret-key"),
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(web.router)
app.include_router(users.router, prefix="/api")
app.include_router(chores.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(activity.router, prefix="/api")
