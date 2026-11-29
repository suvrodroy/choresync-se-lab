"""Business logic service for users, groups, and group memberships."""

from app.repositories.user_repo import UserRepository


class UserService:
    """Coordinates user and group operations."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def create_user(self, username: str, display_name: str) -> dict:
        clean_username = username.strip()
        clean_display_name = display_name.strip()
        if not clean_username or not clean_display_name:
            raise ValueError("Username and display name must not be empty.")

        if self.user_repo.get_user_by_username(clean_username) is not None:
            raise ValueError(f"Username '{clean_username}' already exists.")

        return self.user_repo.create_user(clean_username, clean_display_name)

    def register_user(self, username: str, display_name: str, password: str) -> dict:
        clean_username = username.strip()
        clean_display_name = display_name.strip()
        clean_password = password.strip()
        if not clean_username or not clean_display_name or not clean_password:
            raise ValueError("Username, display name, and password must not be empty.")

        if self.user_repo.get_user_by_username(clean_username) is not None:
            raise ValueError(f"Username '{clean_username}' already exists.")

        return self.user_repo.create_user(
            clean_username, clean_display_name, password=clean_password
        )

    def authenticate_user(self, username: str, password: str) -> dict:
        clean_username = username.strip()
        user = self.user_repo.get_user_by_username(clean_username)
        if user is None or user.get("password") != password:
            raise ValueError("Invalid username or password.")
        return {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
        }

    def get_user(self, user_id: int) -> dict:
        user = self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise LookupError(f"User {user_id} not found.")
        return user

    def get_user_by_username(self, username: str) -> dict | None:
        return self.user_repo.get_user_by_username(username.strip())

    def list_users(self) -> list[dict]:
        return self.user_repo.list_users()

    def create_group(self, name: str, created_by: int) -> dict:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Group name must not be empty.")

        if self.user_repo.get_user_by_id(created_by) is None:
            raise LookupError(f"User {created_by} not found.")

        group = self.user_repo.create_group(clean_name, created_by)
        self.user_repo.add_member(group["id"], created_by)
        return group

    def get_group(self, group_id: int) -> dict:
        group = self.user_repo.get_group_by_id(group_id)
        if group is None:
            raise LookupError(f"Group {group_id} not found.")
        members = self.user_repo.get_group_members(group_id)
        return {**group, "members": members}

    def get_groups_for_user(self, user_id: int) -> list[dict]:
        if self.user_repo.get_user_by_id(user_id) is None:
            raise LookupError(f"User {user_id} not found.")
        return self.user_repo.get_groups_for_user(user_id)

    def add_member_to_group(self, group_id: int, user_id: int) -> dict:
        if self.user_repo.get_group_by_id(group_id) is None:
            raise LookupError(f"Group {group_id} not found.")
        if self.user_repo.get_user_by_id(user_id) is None:
            raise LookupError(f"User {user_id} not found.")
        if self.user_repo.is_member(group_id, user_id):
            raise ValueError(f"User {user_id} is already a member of group {group_id}.")

        return self.user_repo.add_member(group_id, user_id)
