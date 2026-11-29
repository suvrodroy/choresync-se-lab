"""FastAPI router for standalone and composite chore endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.patterns.observer import (
    ActivityLogObserver,
    ChoreEventPublisher,
    DependencyUnlockObserver,
)
from app.repositories.activity_repo import ActivityRepository
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository
from app.schemas import (
    ChoreCompleteRequest,
    ChoreCreate,
    ChoreDependencyCreate,
    ChoreDependencyResponse,
    ChoreResponse,
    ChoreSummaryResponse,
    ErrorResponse,
)
from app.services.chore_service import (
    ChoreService,
    CircularDependencyError,
    PrerequisiteNotMetError,
)

router = APIRouter(tags=["Chores"])


def get_chore_service() -> ChoreService:
    """Dependency provider returning a ChoreService wired to SQLite and activity observers."""
    chore_repo = ChoreRepository()
    user_repo = UserRepository()
    activity_repo = ActivityRepository()
    publisher = ChoreEventPublisher(
        observers=[
            ActivityLogObserver(activity_repo=activity_repo),
            DependencyUnlockObserver(chore_repo=chore_repo, activity_repo=activity_repo),
        ]
    )
    return ChoreService(
        chore_repo=chore_repo,
        user_repo=user_repo,
        publisher=publisher,
    )


@router.post(
    "/chores",
    status_code=status.HTTP_201_CREATED,
    response_model=ChoreResponse,
    summary="Create a chore or sub-chore",
    description="Create a standalone chore or attach a child sub-chore to a parent chore within the same group.",
    responses={
        400: {"model": ErrorResponse, "description": "Validation error or user is not a group member."},
        404: {"model": ErrorResponse, "description": "Group, user, or parent chore not found."},
    },
)
def create_chore(
    payload: ChoreCreate,
    service: ChoreService = Depends(get_chore_service),
) -> ChoreResponse:
    try:
        created = service.create_chore(
            group_id=payload.group_id,
            title=payload.title,
            created_by=payload.created_by,
            description=payload.description,
            difficulty_points=payload.difficulty_points,
            parent_id=payload.parent_id,
        )
        return ChoreResponse(**created)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "/groups/{group_id}/chores",
    response_model=list[ChoreSummaryResponse],
    summary="List chores for a group",
    description="Return all chores in a group with CompositeChore point totals and completion status.",
    responses={
        404: {"model": ErrorResponse, "description": "Group not found."},
    },
)
def list_group_chores(
    group_id: int,
    service: ChoreService = Depends(get_chore_service),
) -> list[ChoreSummaryResponse]:
    try:
        return [ChoreSummaryResponse(**item) for item in service.list_group_chores(group_id)]
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/chores/{chore_id}",
    response_model=ChoreSummaryResponse,
    summary="Get chore composite summary",
    description="Retrieve a chore together with its nested sub-chores, aggregated total_points, and composite is_completed state.",
    responses={
        404: {"model": ErrorResponse, "description": "Chore not found."},
    },
)
def get_chore(
    chore_id: int,
    service: ChoreService = Depends(get_chore_service),
) -> ChoreSummaryResponse:
    try:
        return ChoreSummaryResponse(**service.get_chore_summary(chore_id))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/chores/{chore_id}/dependencies",
    status_code=status.HTTP_201_CREATED,
    response_model=ChoreDependencyResponse,
    summary="Add a prerequisite dependency to a chore",
    description="Require another chore (`depends_on_id`) in the same group to be completed before `chore_id` can be completed.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Circular dependency detected, chores belong to different groups, or dependency already exists.",
        },
        404: {"model": ErrorResponse, "description": "Target chore or prerequisite chore not found."},
    },
)
def add_chore_dependency(
    chore_id: int,
    payload: ChoreDependencyCreate,
    service: ChoreService = Depends(get_chore_service),
) -> ChoreDependencyResponse:
    try:
        link = service.add_dependency(chore_id=chore_id, depends_on_id=payload.depends_on_id)
        return ChoreDependencyResponse(**link)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, CircularDependencyError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post(
    "/chores/{chore_id}/complete",
    response_model=ChoreResponse,
    summary="Complete a chore",
    description="Mark a chore as completed by a member of its household group once all prerequisites are complete.",
    responses={
        400: {"model": ErrorResponse, "description": "Chore already completed, sub-chores incomplete, or user not a member."},
        404: {"model": ErrorResponse, "description": "Chore or completing user not found."},
        409: {"model": ErrorResponse, "description": "Prerequisite chores are not yet completed."},
    },
)
def complete_chore(
    chore_id: int,
    payload: ChoreCompleteRequest,
    service: ChoreService = Depends(get_chore_service),
) -> ChoreResponse:
    try:
        updated = service.complete_chore(chore_id=chore_id, completed_by=payload.completed_by)
        return ChoreResponse(**updated)
    except PrerequisiteNotMetError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
