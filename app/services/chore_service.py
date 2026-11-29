"""Business logic service for standalone and composite chores."""

from app.patterns.composite import ChoreComponent
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository


class ChoreService:
    """Coordinates chore creation, completion, and composite evaluation."""

    def __init__(self, chore_repo: ChoreRepository, user_repo: UserRepository) -> None:
        self.chore_repo = chore_repo
        self.user_repo = user_repo

    def create_chore(
        self,
        group_id: int,
        title: str,
        created_by: int,
        description: str = "",
        difficulty_points: int = 1,
        parent_id: int | None = None,
    ) -> dict:
        raise NotImplementedError("ChoreService.create_chore is not implemented yet")

    def complete_chore(self, chore_id: int, completed_by: int) -> dict:
        raise NotImplementedError("ChoreService.complete_chore is not implemented yet")

    def build_chore_component(self, chore_id: int) -> ChoreComponent:
        raise NotImplementedError("ChoreService.build_chore_component is not implemented yet")

    def get_chore_summary(self, chore_id: int) -> dict:
        raise NotImplementedError("ChoreService.get_chore_summary is not implemented yet")

    def list_group_chores(self, group_id: int) -> list[dict]:
        raise NotImplementedError("ChoreService.list_group_chores is not implemented yet")
