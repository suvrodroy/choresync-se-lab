"""Business logic service for group contribution leaderboards."""

from app.patterns.strategy import (
    CountRankingStrategy,
    RankingStrategy,
    WeightedEffortStrategy,
)
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository


class StatsService:
    """Computes group contribution rankings using selectable RankingStrategy implementations."""

    STRATEGIES: dict[str, type[RankingStrategy]] = {
        "count": CountRankingStrategy,
        "weighted": WeightedEffortStrategy,
    }

    def __init__(self, chore_repo: ChoreRepository, user_repo: UserRepository) -> None:
        self.chore_repo = chore_repo
        self.user_repo = user_repo

    def get_leaderboard(self, group_id: int, mode: str = "count") -> dict:
        """Return the ranked leaderboard for a household group."""
        if self.user_repo.get_group_by_id(group_id) is None:
            raise LookupError(f"Group {group_id} not found.")

        clean_mode = mode.strip().lower()
        strategy_cls = self.STRATEGIES.get(clean_mode)
        if strategy_cls is None:
            raise ValueError(
                f"Unsupported leaderboard mode '{mode}'. Choose from: {', '.join(self.STRATEGIES)}."
            )

        members = self.user_repo.get_group_members(group_id)
        chores = self.chore_repo.list_chores_by_group(group_id)
        completed_chores = [chore for chore in chores if chore.get("completed")]

        entries = strategy_cls().rank(members=members, completed_chores=completed_chores)
        return {
            "group_id": group_id,
            "mode": clean_mode,
            "entries": entries,
        }
