"""Composite design pattern for standalone and nested household chores."""

from abc import ABC, abstractmethod


class ChoreComponent(ABC):
    """Abstract base component for single and composite chores."""

    @abstractmethod
    def total_points(self) -> int:
        """Calculate total difficulty points for this chore component."""
        raise NotImplementedError("total_points is not implemented yet")

    @abstractmethod
    def is_completed(self) -> bool:
        """Return whether this chore component is fully completed."""
        raise NotImplementedError("is_completed is not implemented yet")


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
        raise NotImplementedError("SingleChore.__init__ is not implemented yet")

    def total_points(self) -> int:
        raise NotImplementedError("SingleChore.total_points is not implemented yet")

    def is_completed(self) -> bool:
        raise NotImplementedError("SingleChore.is_completed is not implemented yet")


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
        raise NotImplementedError("CompositeChore.__init__ is not implemented yet")

    def add(self, component: ChoreComponent) -> None:
        """Attach a child chore component."""
        raise NotImplementedError("CompositeChore.add is not implemented yet")

    def remove(self, component: ChoreComponent) -> None:
        """Detach a child chore component."""
        raise NotImplementedError("CompositeChore.remove is not implemented yet")

    def total_points(self) -> int:
        raise NotImplementedError("CompositeChore.total_points is not implemented yet")

    def is_completed(self) -> bool:
        raise NotImplementedError("CompositeChore.is_completed is not implemented yet")
