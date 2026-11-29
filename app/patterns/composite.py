"""Composite design pattern for standalone and nested household chores."""

from abc import ABC, abstractmethod


class ChoreComponent(ABC):
    """Abstract base component for single and composite chores."""

    @abstractmethod
    def total_points(self) -> int:
        """Calculate total difficulty points for this chore component."""

    @abstractmethod
    def is_completed(self) -> bool:
        """Return whether this chore component is fully completed."""


class SingleChore(ChoreComponent):
    """Leaf chore component representing a single actionable task."""

    def __init__(
        self,
        chore_id: int,
        title: str,
        difficulty_points: int = 1,
        completed: bool = False,
        description: str = "",
        group_id: int = 0,
        created_by: int = 0,
        completed_by: int | None = None,
        parent_id: int | None = None,
    ) -> None:
        self.chore_id = chore_id
        self.title = title
        self.difficulty_points = difficulty_points
        self.completed = bool(completed)
        self.description = description
        self.group_id = group_id
        self.created_by = created_by
        self.completed_by = completed_by
        self.parent_id = parent_id

    def total_points(self) -> int:
        return self.difficulty_points

    def is_completed(self) -> bool:
        return self.completed


class CompositeChore(ChoreComponent):
    """Composite chore component aggregating child chore components."""

    def __init__(
        self,
        chore_id: int,
        title: str,
        description: str = "",
        group_id: int = 0,
        created_by: int = 0,
        completed_by: int | None = None,
        parent_id: int | None = None,
        children: list[ChoreComponent] | None = None,
    ) -> None:
        self.chore_id = chore_id
        self.title = title
        self.description = description
        self.group_id = group_id
        self.created_by = created_by
        self.completed_by = completed_by
        self.parent_id = parent_id
        self.children: list[ChoreComponent] = list(children) if children else []

    def add(self, component: ChoreComponent) -> None:
        """Attach a child chore component."""
        self.children.append(component)

    def remove(self, component: ChoreComponent) -> None:
        """Detach a child chore component."""
        self.children.remove(component)

    def total_points(self) -> int:
        return sum(child.total_points() for child in self.children)

    def is_completed(self) -> bool:
        if not self.children:
            return False
        return all(child.is_completed() for child in self.children)
