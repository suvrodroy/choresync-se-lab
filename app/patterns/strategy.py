"""Strategy design pattern for household contribution leaderboard rankings."""

from abc import ABC, abstractmethod


class RankingStrategy(ABC):
    """Abstract ranking strategy computing ordered leaderboard entries."""

    @abstractmethod
    def rank(self, members: list[dict], completed_chores: list[dict]) -> list[dict]:
        """Return ranked leaderboard entries for group members."""


def _compute_member_rankings(
    members: list[dict],
    completed_chores: list[dict],
    score_key: str,
) -> list[dict]:
    """Aggregate completed chore counts and effort points and sort by score_key."""
    stats_by_user: dict[int, dict] = {
        member["id"]: {
            "user_id": member["id"],
            "username": member["username"],
            "display_name": member["display_name"],
            "completed_count": 0,
            "total_points": 0,
        }
        for member in members
    }

    for chore in completed_chores:
        if not chore.get("completed"):
            continue
        actor_id = chore.get("completed_by")
        if actor_id in stats_by_user:
            stats_by_user[actor_id]["completed_count"] += 1
            stats_by_user[actor_id]["total_points"] += int(
                chore.get("difficulty_points", 0)
            )

    ordered = sorted(
        stats_by_user.values(),
        key=lambda item: (-item[score_key], item["user_id"]),
    )

    return [
        {
            "rank": index,
            **entry,
            "score": entry[score_key],
        }
        for index, entry in enumerate(ordered, start=1)
    ]


class CountRankingStrategy(RankingStrategy):
    """Ranks members by total number of completed chores."""

    def rank(self, members: list[dict], completed_chores: list[dict]) -> list[dict]:
        return _compute_member_rankings(members, completed_chores, score_key="completed_count")


class WeightedEffortStrategy(RankingStrategy):
    """Ranks members by cumulative difficulty points earned from completed chores."""

    def rank(self, members: list[dict], completed_chores: list[dict]) -> list[dict]:
        return _compute_member_rankings(members, completed_chores, score_key="total_points")
