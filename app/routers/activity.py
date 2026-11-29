"""FastAPI router for group activity feed and unlock notification endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.repositories.activity_repo import ActivityRepository
from app.repositories.user_repo import UserRepository
from app.schemas import ActivityLogResponse, ErrorResponse

router = APIRouter(tags=["Activity"])


def get_activity_deps() -> tuple[ActivityRepository, UserRepository]:
    """Dependency provider returning ActivityRepository and UserRepository."""
    return ActivityRepository(), UserRepository()


@router.get(
    "/groups/{group_id}/activity",
    response_model=list[ActivityLogResponse],
    summary="List group activity feed",
    description="Retrieve chronological activity logs and dependent chore unlock alerts for a household group.",
    responses={
        404: {"model": ErrorResponse, "description": "Group not found."},
    },
)
def list_group_activity(
    group_id: int,
    repos: tuple[ActivityRepository, UserRepository] = Depends(get_activity_deps),
) -> list[ActivityLogResponse]:
    activity_repo, user_repo = repos
    if user_repo.get_group_by_id(group_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group {group_id} not found.",
        )
    logs = activity_repo.list_group_activity(group_id)
    return [ActivityLogResponse(**entry) for entry in logs]
