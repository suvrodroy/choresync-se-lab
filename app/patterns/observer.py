"""Observer design pattern for chore completion events and activity notifications."""

from abc import ABC, abstractmethod

from app.repositories.activity_repo import ActivityRepository
from app.repositories.chore_repo import ChoreRepository


class ChoreObserver(ABC):
    """Abstract observer notified when chore domain events occur."""

    @abstractmethod
    def update(self, event: dict) -> None:
        """Handle a published chore event payload."""


class ChoreEventPublisher:
    """Subject/publisher maintaining subscribed ChoreObserver instances."""

    def __init__(self, observers: list[ChoreObserver] | None = None) -> None:
        self._observers: list[ChoreObserver] = list(observers) if observers else []

    def subscribe(self, observer: ChoreObserver) -> None:
        """Register an observer if not already subscribed."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: ChoreObserver) -> None:
        """Remove a subscribed observer."""
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: dict) -> None:
        """Broadcast an event payload to all subscribed observers."""
        for observer in list(self._observers):
            observer.update(event)


class ActivityLogObserver(ChoreObserver):
    """Observer that records chore completion events into activity_logs."""

    def __init__(self, activity_repo: ActivityRepository) -> None:
        self.activity_repo = activity_repo

    def update(self, event: dict) -> None:
        chore = event["chore"]
        actor_id = event["actor_id"]
        event_type = event.get("event_type", "CHORE_COMPLETED")
        self.activity_repo.log_event(
            group_id=chore["group_id"],
            actor_id=actor_id,
            chore_id=chore["id"],
            event_type=event_type,
            message=f"Chore '{chore['title']}' completed by user {actor_id}.",
        )


class DependencyUnlockObserver(ChoreObserver):
    """Observer that detects newly unlocked dependent chores and logs UNLOCKED alerts."""

    def __init__(
        self,
        chore_repo: ChoreRepository,
        activity_repo: ActivityRepository,
    ) -> None:
        self.chore_repo = chore_repo
        self.activity_repo = activity_repo

    def update(self, event: dict) -> None:
        chore = event["chore"]
        actor_id = event["actor_id"]
        get_dependents = getattr(self.chore_repo, "get_dependents", None)
        if not callable(get_dependents):
            return

        dependents = get_dependents(chore["id"])
        get_prerequisites = getattr(self.chore_repo, "get_prerequisites", None)

        for dependent in dependents:
            if dependent.get("completed"):
                continue

            if callable(get_prerequisites):
                prereqs = get_prerequisites(dependent["id"])
                all_done = all(
                    p["id"] == chore["id"] or bool(p.get("completed"))
                    for p in prereqs
                )
                if not all_done:
                    continue

            self.activity_repo.log_event(
                group_id=dependent["group_id"],
                actor_id=actor_id,
                chore_id=dependent["id"],
                event_type="UNLOCKED",
                message=(
                    f"Chore '{dependent['title']}' is now unlocked after "
                    f"'{chore['title']}' was completed."
                ),
            )
