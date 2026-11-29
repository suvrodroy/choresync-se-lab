"""FastAPI router for user and household group endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.repositories.user_repo import UserRepository
from app.schemas import (
    ErrorResponse,
    GroupCreate,
    GroupDetailResponse,
    GroupMemberAdd,
    GroupMemberResponse,
    GroupResponse,
    UserCreate,
    UserResponse,
)
from app.services.user_service import UserService

router = APIRouter(tags=["Users & Groups"])


def get_user_service() -> UserService:
    """Dependency provider returning a UserService wired to SQLite."""
    return UserService(user_repo=UserRepository())


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
    summary="Create a new user",
    description="Register a new ChoreSync user with a unique username and display name.",
    responses={
        400: {"model": ErrorResponse, "description": "Duplicate username or invalid input."},
    },
)
def create_user(
    payload: UserCreate,
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    try:
        return UserResponse(**service.create_user(payload.username, payload.display_name))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="List all users",
    description="Retrieve all registered ChoreSync users ordered by ID.",
)
def list_users(service: UserService = Depends(get_user_service)) -> list[UserResponse]:
    return [UserResponse(**u) for u in service.list_users()]


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    description="Retrieve a single user record by numeric ID.",
    responses={
        404: {"model": ErrorResponse, "description": "User not found."},
    },
)
def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    try:
        return UserResponse(**service.get_user(user_id))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/groups",
    status_code=status.HTTP_201_CREATED,
    response_model=GroupResponse,
    summary="Create a household group",
    description="Create a new household group and automatically add the creator as its first member.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid group name."},
        404: {"model": ErrorResponse, "description": "Creator user not found."},
    },
)
def create_group(
    payload: GroupCreate,
    service: UserService = Depends(get_user_service),
) -> GroupResponse:
    try:
        return GroupResponse(**service.create_group(payload.name, payload.created_by))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "/groups/{group_id}",
    response_model=GroupDetailResponse,
    summary="Get household group details",
    description="Retrieve a household group along with its current member list.",
    responses={
        404: {"model": ErrorResponse, "description": "Group not found."},
    },
)
def get_group(
    group_id: int,
    service: UserService = Depends(get_user_service),
) -> GroupDetailResponse:
    try:
        return GroupDetailResponse(**service.get_group(group_id))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/groups/{group_id}/members",
    status_code=status.HTTP_201_CREATED,
    response_model=GroupMemberResponse,
    summary="Add a member to a group",
    description="Attach an existing user to an existing household group.",
    responses={
        400: {"model": ErrorResponse, "description": "User is already a member of the group."},
        404: {"model": ErrorResponse, "description": "Group or user not found."},
    },
)
def add_group_member(
    group_id: int,
    payload: GroupMemberAdd,
    service: UserService = Depends(get_user_service),
) -> GroupMemberResponse:
    try:
        return GroupMemberResponse(**service.add_member_to_group(group_id, payload.user_id))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
