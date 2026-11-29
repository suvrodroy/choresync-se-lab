"""Business logic service for users, groups, and group memberships."""

from app.repositories.user_repo import UserRepository


class UserService:
    """Coordinates user and group operations."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def create_user(self, username: str, display_name: str) -> dict:
        raise NotImplementedError("UserService.create_user is not implemented yet")

    def get_user(self, user_id: int) -> dict:
        raise NotImplementedError("UserService.get_user is not implemented yet")

    def list_users(self) -> list[dict]:
        raise NotImplementedError("UserService.list_users is not implemented yet")

    def create_group(self, name: str, created_by: int) -> dict:
        raise NotImplementedError("UserService.create_group is not implemented yet")

    def get_group(self, group_id: int) -> dict:
        raise NotImplementedError("UserService.get_group is not implemented yet")

    def add_member_to_group(self, group_id: int, user_id: int) -> dict:
        raise NotImplementedError("UserService.add_member_to_group is not implemented yet")
