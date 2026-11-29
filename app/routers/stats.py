"""FastAPI router for group contribution leaderboard endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository
from app.schemas import ErrorResponse, LeaderboardResponse
from app.services.stats_service import StatsService

router = APIRouter(tags=["Leaderboard"])


def get_stats_service() -> StatsService:
    """Dependency provider returning a StatsService wired to SQLite."""
    return StatsService(
        chore_repo=ChoreRepository(),
        user_repo=UserRepository(),
    )


@router.get(
    "/groups/{group_id}/leaderboard",
    response_model=LeaderboardResponse,
    summary="Get group contribution leaderboard",
    description="Rank group members either by total completed chore count (`count`) or by sum of difficulty points (`weighted`).",
    responses={
        400: {"model": ErrorResponse, "description": "Unsupported ranking mode."},
        404: {"model": ErrorResponse, "description": "Group not found."},
    },
)
def get_group_leaderboard(
    group_id: int,
    mode: Literal["count", "weighted"] = Query(
        default="count",
        description="Ranking strategy: 'count' ranks by completed chores; 'weighted' ranks by total difficulty points.",
        examples=["weighted"],
    ),
    service: StatsService = Depends(get_stats_service),
) -> LeaderboardResponse:
    try:
        return LeaderboardResponse(**service.get_leaderboard(group_id=group_id, mode=mode))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
