"""SQLite repository for users, groups, and group memberships."""


class UserRepository:
    """Data access layer for users and household groups."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    def create_user(self, username: str, display_name: str) -> dict:
        raise NotImplementedError("UserRepository.create_user is not implemented yet")

    def get_user_by_id(self, user_id: int) -> dict | None:
        raise NotImplementedError("UserRepository.get_user_by_id is not implemented yet")

    def get_user_by_username(self, username: str) -> dict | None:
        raise NotImplementedError("UserRepository.get_user_by_username is not implemented yet")

    def list_users(self) -> list[dict]:
        raise NotImplementedError("UserRepository.list_users is not implemented yet")

    def create_group(self, name: str, created_by: int) -> dict:
        raise NotImplementedError("UserRepository.create_group is not implemented yet")

    def get_group_by_id(self, group_id: int) -> dict | None:
        raise NotImplementedError("UserRepository.get_group_by_id is not implemented yet")

    def add_member(self, group_id: int, user_id: int) -> dict:
        raise NotImplementedError("UserRepository.add_member is not implemented yet")

    def is_member(self, group_id: int, user_id: int) -> bool:
        raise NotImplementedError("UserRepository.is_member is not implemented yet")

    def get_group_members(self, group_id: int) -> list[dict]:
        raise NotImplementedError("UserRepository.get_group_members is not implemented yet")
