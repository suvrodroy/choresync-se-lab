"""Pydantic schemas for ChoreSync request and response contracts."""

from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    """Standard error payload returned for 400 and 404 responses."""

    detail: str = Field(..., description="Human-readable error explanation.", examples=["User 99 not found."])


class UserCreate(BaseModel):
    """Request payload for creating a new user."""

    username: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Unique username identifier for the household member.",
        examples=["alice"],
    )
    display_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Display name shown in group rosters and chore logs.",
        examples=["Alice Smith"],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "alice",
                "display_name": "Alice Smith",
            }
        }
    )


class UserResponse(BaseModel):
    """Response payload representing a registered user."""

    id: int = Field(..., description="Unique numeric user ID.", examples=[1])
    username: str = Field(..., description="Unique username.", examples=["alice"])
    display_name: str = Field(..., description="User display name.", examples=["Alice Smith"])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "username": "alice",
                "display_name": "Alice Smith",
            }
        }
    )


class GroupCreate(BaseModel):
    """Request payload for creating a household group."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the household or roommate group.",
        examples=["Apartment 4B"],
    )
    created_by: int = Field(
        ...,
        ge=1,
        description="User ID of the member creating the group.",
        examples=[1],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Apartment 4B",
                "created_by": 1,
            }
        }
    )


class GroupResponse(BaseModel):
    """Response payload representing a household group."""

    id: int = Field(..., description="Unique numeric group ID.", examples=[1])
    name: str = Field(..., description="Household group name.", examples=["Apartment 4B"])
    created_by: int = Field(..., description="Creator user ID.", examples=[1])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Apartment 4B",
                "created_by": 1,
            }
        }
    )


class GroupDetailResponse(GroupResponse):
    """Detailed group response including all current members."""

    members: list[UserResponse] = Field(
        default_factory=list,
        description="List of users belonging to the group.",
    )


class GroupMemberAdd(BaseModel):
    """Request payload for adding an existing user to a group."""

    user_id: int = Field(
        ...,
        ge=1,
        description="User ID to add to the household group.",
        examples=[2],
    )

    model_config = ConfigDict(json_schema_extra={"example": {"user_id": 2}})


class GroupMemberResponse(BaseModel):
    """Response payload confirming a group membership."""

    group_id: int = Field(..., description="Group ID.", examples=[1])
    user_id: int = Field(..., description="Member user ID.", examples=[2])


class ChoreCreate(BaseModel):
    """Request payload for creating a standalone chore or child sub-chore."""

    group_id: int = Field(..., ge=1, description="Target household group ID.", examples=[1])
    title: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Short actionable chore title.",
        examples=["Kitchen Deep Clean"],
    )
    created_by: int = Field(
        ...,
        ge=1,
        description="User ID of the group member creating the chore.",
        examples=[1],
    )
    description: str = Field(
        default="",
        max_length=500,
        description="Optional detailed instructions for completing the chore.",
        examples=["Scrub counters, wash dishes, and mop floor."],
    )
    difficulty_points: int = Field(
        default=1,
        ge=1,
        le=100,
        description="Effort score awarded upon completion (1-100).",
        examples=[5],
    )
    parent_id: int | None = Field(
        default=None,
        ge=1,
        description="Optional parent chore ID when creating a nested sub-chore.",
        examples=[None],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "group_id": 1,
                "title": "Vacuum living room",
                "created_by": 1,
                "description": "Use the cordless vacuum under the sofa too.",
                "difficulty_points": 5,
                "parent_id": None,
            }
        }
    )


class ChoreCompleteRequest(BaseModel):
    """Request payload for marking a chore as completed."""

    completed_by: int = Field(
        ...,
        ge=1,
        description="User ID of the group member who completed the chore.",
        examples=[2],
    )

    model_config = ConfigDict(json_schema_extra={"example": {"completed_by": 2}})


class ChoreResponse(BaseModel):
    """Response payload representing a persisted chore record."""

    id: int = Field(..., description="Unique numeric chore ID.", examples=[10])
    group_id: int = Field(..., description="Owning group ID.", examples=[1])
    parent_id: int | None = Field(default=None, description="Parent chore ID if this is a sub-chore.", examples=[None])
    title: str = Field(..., description="Chore title.", examples=["Vacuum living room"])
    description: str = Field(..., description="Chore instructions.", examples=["Use the cordless vacuum."])
    difficulty_points: int = Field(..., description="Base difficulty points.", examples=[5])
    completed: bool = Field(..., description="Whether this chore record is marked completed.", examples=[False])
    created_by: int = Field(..., description="User ID of the chore creator.", examples=[1])
    completed_by: int | None = Field(default=None, description="User ID of the member who completed it.", examples=[None])


class ChoreSummaryResponse(ChoreResponse):
    """Composite-aware chore summary aggregating sub-chore points and completion."""

    total_points: int = Field(
        ...,
        description="Aggregated points across sub-chores (or base points for a leaf chore).",
        examples=[10],
    )
    is_completed: bool = Field(
        ...,
        description="True when a leaf chore is done or all child sub-chores are done.",
        examples=[False],
    )
    sub_chores: list["ChoreSummaryResponse"] = Field(
        default_factory=list,
        description="Nested child sub-chores belonging to this chore.",
    )


ChoreSummaryResponse.model_rebuild()


class ActivityLogResponse(BaseModel):
    """Response payload representing an activity feed event or unlock alert."""

    id: int = Field(..., ge=1, description="Unique numeric activity log ID.", examples=[1])
    group_id: int = Field(..., ge=1, description="Household group ID.", examples=[1])
    actor_id: int = Field(..., ge=1, description="User ID who triggered the event.", examples=[2])
    chore_id: int = Field(..., ge=1, description="Related chore ID.", examples=[10])
    event_type: str = Field(
        ...,
        description="Event classification such as 'CHORE_COMPLETED' or 'UNLOCKED'.",
        examples=["CHORE_COMPLETED"],
    )
    message: str = Field(
        ...,
        description="Human-readable description of the activity event.",
        examples=["Chore 'Sweep floor' completed by user 2."],
    )
    created_at: str = Field(
        ...,
        description="UTC timestamp when the event was recorded.",
        examples=["2026-11-29 14:10:00"],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "group_id": 1,
                "actor_id": 2,
                "chore_id": 10,
                "event_type": "CHORE_COMPLETED",
                "message": "Chore 'Sweep floor' completed by user 2.",
                "created_at": "2026-11-29 14:10:00",
            }
        }
    )


class ChoreDependencyCreate(BaseModel):
    """Request payload for linking a prerequisite chore."""

    depends_on_id: int = Field(
        ...,
        ge=1,
        description="ID of the prerequisite chore that must be completed first.",
        examples=[1],
    )

    model_config = ConfigDict(json_schema_extra={"example": {"depends_on_id": 1}})


class ChoreDependencyResponse(BaseModel):
    """Response payload confirming a chore prerequisite link."""

    chore_id: int = Field(..., description="Dependent chore ID.", examples=[2])
    depends_on_id: int = Field(..., description="Prerequisite chore ID.", examples=[1])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "chore_id": 2,
                "depends_on_id": 1,
            }
        }
    )


class LeaderboardEntryResponse(BaseModel):
    """Single ranked member entry on a group contribution leaderboard."""

    rank: int = Field(..., ge=1, description="1-based position on the leaderboard.", examples=[1])
    user_id: int = Field(..., ge=1, description="Member user ID.", examples=[2])
    username: str = Field(..., description="Member username.", examples=["bob"])
    display_name: str = Field(..., description="Member display name.", examples=["Bob Lee"])
    completed_count: int = Field(..., ge=0, description="Total completed chores by this member.", examples=[4])
    total_points: int = Field(..., ge=0, description="Total difficulty points earned by this member.", examples=[18])
    score: int = Field(..., ge=0, description="Active ranking score according to the selected strategy.", examples=[18])


class LeaderboardResponse(BaseModel):
    """Group contribution leaderboard computed via the selected ranking strategy."""

    group_id: int = Field(..., ge=1, description="Household group ID.", examples=[1])
    mode: str = Field(..., description="Ranking strategy used ('count' or 'weighted').", examples=["weighted"])
    entries: list[LeaderboardEntryResponse] = Field(
        default_factory=list,
        description="Members ordered from highest score to lowest score.",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "group_id": 1,
                "mode": "weighted",
                "entries": [
                    {
                        "rank": 1,
                        "user_id": 2,
                        "username": "bob",
                        "display_name": "Bob Lee",
                        "completed_count": 2,
                        "total_points": 15,
                        "score": 15,
                    },
                    {
                        "rank": 2,
                        "user_id": 1,
                        "username": "alice",
                        "display_name": "Alice Smith",
                        "completed_count": 3,
                        "total_points": 9,
                        "score": 9,
                    },
                ],
            }
        }
    )
