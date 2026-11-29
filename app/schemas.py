"""Pydantic schemas for ChoreSync request and response contracts."""

from pydantic import BaseModel


class UserCreate(BaseModel):
    """Stub schema for creating a user."""

    username: str
    display_name: str
