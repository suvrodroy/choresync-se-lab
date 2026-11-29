"""Business logic service for standalone and composite chores."""

from collections import deque

from app.patterns.composite import ChoreComponent, CompositeChore, SingleChore
from app.patterns.observer import ChoreEventPublisher
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository


class PrerequisiteNotMetError(Exception):
    """Raised when attempting to complete a chore whose prerequisites are incomplete."""


class CircularDependencyError(Exception):
    """Raised when linking two chores would introduce a dependency cycle."""


class ChoreService:
    """Coordinates chore creation, completion, and composite evaluation."""

    def __init__(
        self,
        chore_repo: ChoreRepository,
        user_repo: UserRepository,
        publisher: ChoreEventPublisher | None = None,
    ) -> None:
        self.chore_repo = chore_repo
        self.user_repo = user_repo
        self.publisher = publisher

    def _require_group_member(self, group_id: int, user_id: int) -> None:
        if self.user_repo.get_group_by_id(group_id) is None:
            raise LookupError(f"Group {group_id} not found.")
        if self.user_repo.get_user_by_id(user_id) is None:
            raise LookupError(f"User {user_id} not found.")
        if not self.user_repo.is_member(group_id, user_id):
            raise ValueError(f"User {user_id} is not a member of group {group_id}.")

    def create_chore(
        self,
        group_id: int,
        title: str,
        created_by: int,
        description: str = "",
        difficulty_points: int = 1,
        parent_id: int | None = None,
    ) -> dict:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Chore title must not be empty.")
        if difficulty_points < 1:
            raise ValueError("Difficulty points must be at least 1.")

        self._require_group_member(group_id, created_by)

        if parent_id is not None:
            parent = self.chore_repo.get_chore_by_id(parent_id)
            if parent is None:
                raise LookupError(f"Parent chore {parent_id} not found.")
            if parent["group_id"] != group_id:
                raise ValueError("Parent chore must belong to the same group.")

        return self.chore_repo.create_chore(
            group_id=group_id,
            title=clean_title,
            created_by=created_by,
            description=description.strip(),
            difficulty_points=difficulty_points,
            parent_id=parent_id,
        )

    def add_dependency(self, chore_id: int, depends_on_id: int) -> dict:
        """Link depends_on_id as a prerequisite for chore_id."""
        chore = self.chore_repo.get_chore_by_id(chore_id)
        if chore is None:
            raise LookupError(f"Chore {chore_id} not found.")

        prereq = self.chore_repo.get_chore_by_id(depends_on_id)
        if prereq is None:
            raise LookupError(f"Prerequisite chore {depends_on_id} not found.")

        if chore["group_id"] != prereq["group_id"]:
            raise ValueError("Chores in a dependency link must belong to the same group.")

        existing = self.chore_repo.get_prerequisites(chore_id)
        if any(item["id"] == depends_on_id for item in existing):
            raise ValueError(
                f"Chore {chore_id} already depends on chore {depends_on_id}."
            )

        if self._creates_cycle(chore_id, depends_on_id):
            raise CircularDependencyError(
                f"Adding dependency {chore_id} -> {depends_on_id} would create a circular dependency."
            )

        return self.chore_repo.add_dependency(chore_id, depends_on_id)

    def _creates_cycle(self, chore_id: int, depends_on_id: int) -> bool:
        """Return True if depends_on_id reaches chore_id via prerequisite edges (BFS)."""
        if chore_id == depends_on_id:
            return True

        visited: set[int] = set()
        queue: deque[int] = deque([depends_on_id])
        while queue:
            current_id = queue.popleft()
            if current_id == chore_id:
                return True
            if current_id in visited:
                continue
            visited.add(current_id)
            for prereq in self.chore_repo.get_prerequisites(current_id):
                prereq_id = prereq["id"]
                if prereq_id not in visited:
                    queue.append(prereq_id)
        return False

    def complete_chore(self, chore_id: int, completed_by: int) -> dict:
        chore = self.chore_repo.get_chore_by_id(chore_id)
        if chore is None:
            raise LookupError(f"Chore {chore_id} not found.")
        if chore["completed"]:
            raise ValueError(f"Chore {chore_id} is already completed.")

        self._require_group_member(chore["group_id"], completed_by)

        prerequisites = self.chore_repo.get_prerequisites(chore_id)
        incomplete_prereqs = [p for p in prerequisites if not p["completed"]]
        if incomplete_prereqs:
            titles = ", ".join(f"'{p['title']}' (id={p['id']})" for p in incomplete_prereqs)
            raise PrerequisiteNotMetError(
                f"Cannot complete chore {chore_id}; incomplete prerequisites: {titles}."
            )

        sub_chores = self.chore_repo.get_sub_chores(chore_id)
        if sub_chores:
            component = self.build_chore_component(chore_id)
            if not component.is_completed():
                raise ValueError(
                    f"Cannot mark composite chore {chore_id} completed while sub-chores remain incomplete."
                )

        updated = self.chore_repo.mark_completed(chore_id, completed_by)
        if updated is None:
            raise LookupError(f"Chore {chore_id} not found.")

        if self.publisher is not None:
            self.publisher.notify(
                {
                    "event_type": "CHORE_COMPLETED",
                    "chore": updated,
                    "actor_id": completed_by,
                }
            )
        return updated

    def build_chore_component(self, chore_id: int) -> ChoreComponent:
        chore = self.chore_repo.get_chore_by_id(chore_id)
        if chore is None:
            raise LookupError(f"Chore {chore_id} not found.")

        sub_chores = self.chore_repo.get_sub_chores(chore_id)
        if not sub_chores:
            return SingleChore(
                chore_id=chore["id"],
                title=chore["title"],
                difficulty_points=chore["difficulty_points"],
                completed=chore["completed"],
                description=chore["description"],
                group_id=chore["group_id"],
                created_by=chore["created_by"],
                completed_by=chore["completed_by"],
                parent_id=chore["parent_id"],
            )

        composite = CompositeChore(
            chore_id=chore["id"],
            title=chore["title"],
            description=chore["description"],
            group_id=chore["group_id"],
            created_by=chore["created_by"],
            completed_by=chore["completed_by"],
            parent_id=chore["parent_id"],
        )
        for sub in sub_chores:
            composite.add(self.build_chore_component(sub["id"]))
        return composite

    def get_chore_summary(self, chore_id: int) -> dict:
        chore = self.chore_repo.get_chore_by_id(chore_id)
        if chore is None:
            raise LookupError(f"Chore {chore_id} not found.")

        component = self.build_chore_component(chore_id)
        sub_chores = self.chore_repo.get_sub_chores(chore_id)
        return {
            **chore,
            "total_points": component.total_points(),
            "is_completed": component.is_completed(),
            "sub_chores": [self.get_chore_summary(sub["id"]) for sub in sub_chores],
        }

    def list_group_chores(self, group_id: int) -> list[dict]:
        if self.user_repo.get_group_by_id(group_id) is None:
            raise LookupError(f"Group {group_id} not found.")
        chores = self.chore_repo.list_chores_by_group(group_id)
        return [self.get_chore_summary(chore["id"]) for chore in chores]
