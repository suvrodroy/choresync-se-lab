"""SQLite repository for standalone and nested chores."""


class ChoreRepository:
    """Data access layer for chores."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    def create_chore(
        self,
        group_id: int,
        title: str,
        created_by: int,
        description: str = "",
        difficulty_points: int = 1,
        parent_id: int | None = None,
    ) -> dict:
        raise NotImplementedError("ChoreRepository.create_chore is not implemented yet")

    def get_chore_by_id(self, chore_id: int) -> dict | None:
        raise NotImplementedError("ChoreRepository.get_chore_by_id is not implemented yet")

    def list_chores_by_group(self, group_id: int) -> list[dict]:
        raise NotImplementedError("ChoreRepository.list_chores_by_group is not implemented yet")

    def get_sub_chores(self, parent_id: int) -> list[dict]:
        raise NotImplementedError("ChoreRepository.get_sub_chores is not implemented yet")

    def mark_completed(self, chore_id: int, completed_by: int) -> dict | None:
        raise NotImplementedError("ChoreRepository.mark_completed is not implemented yet")
