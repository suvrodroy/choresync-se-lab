"""Unit tests for Leaderboard Strategy pattern and StatsService."""

from unittest.mock import MagicMock

import pytest

from app.patterns.strategy import (
    CountRankingStrategy,
    RankingStrategy,
    WeightedEffortStrategy,
)
from app.services.stats_service import StatsService


@pytest.fixture
def sample_members() -> list[dict]:
    return [
        {"id": 1, "username": "alice", "display_name": "Alice Smith"},
        {"id": 2, "username": "bob", "display_name": "Bob Lee"},
        {"id": 3, "username": "carol", "display_name": "Carol Diaz"},
    ]


@pytest.fixture
def sample_chores() -> list[dict]:
    return [
        # Alice completed 3 easy chores (total 4 pts)
        {"id": 10, "completed": True, "completed_by": 1, "difficulty_points": 1},
        {"id": 11, "completed": True, "completed_by": 1, "difficulty_points": 2},
        {"id": 12, "completed": True, "completed_by": 1, "difficulty_points": 1},
        # Bob completed 2 heavy chores (total 15 pts)
        {"id": 13, "completed": True, "completed_by": 2, "difficulty_points": 8},
        {"id": 14, "completed": True, "completed_by": 2, "difficulty_points": 7},
        # Incomplete chore should not be counted
        {"id": 15, "completed": False, "completed_by": None, "difficulty_points": 20},
    ]


def test_count_ranking_strategy_orders_by_completed_count(
    sample_members: list[dict], sample_chores: list[dict]
) -> None:
    strategy = CountRankingStrategy()
    assert isinstance(strategy, RankingStrategy)

    ranked = strategy.rank(sample_members, [c for c in sample_chores if c["completed"]])

    assert [entry["username"] for entry in ranked] == ["alice", "bob", "carol"]
    assert ranked[0]["rank"] == 1
    assert ranked[0]["score"] == 3
    assert ranked[1]["score"] == 2
    assert ranked[2]["score"] == 0


def test_weighted_effort_strategy_orders_by_difficulty_points(
    sample_members: list[dict], sample_chores: list[dict]
) -> None:
    strategy = WeightedEffortStrategy()
    assert isinstance(strategy, RankingStrategy)

    ranked = strategy.rank(sample_members, [c for c in sample_chores if c["completed"]])

    assert [entry["username"] for entry in ranked] == ["bob", "alice", "carol"]
    assert ranked[0]["rank"] == 1
    assert ranked[0]["score"] == 15
    assert ranked[1]["score"] == 4
    assert ranked[2]["score"] == 0


def test_stats_service_get_leaderboard_modes(
    sample_members: list[dict], sample_chores: list[dict]
) -> None:
    mock_chore_repo = MagicMock()
    mock_user_repo = MagicMock()
    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_group_members.return_value = sample_members
    mock_chore_repo.list_chores_by_group.return_value = sample_chores

    service = StatsService(chore_repo=mock_chore_repo, user_repo=mock_user_repo)

    count_board = service.get_leaderboard(group_id=1, mode="count")
    assert count_board["mode"] == "count"
    assert count_board["entries"][0]["username"] == "alice"

    weighted_board = service.get_leaderboard(group_id=1, mode="weighted")
    assert weighted_board["mode"] == "weighted"
    assert weighted_board["entries"][0]["username"] == "bob"


def test_stats_service_missing_group_and_invalid_mode() -> None:
    mock_chore_repo = MagicMock()
    mock_user_repo = MagicMock()
    service = StatsService(chore_repo=mock_chore_repo, user_repo=mock_user_repo)

    mock_user_repo.get_group_by_id.return_value = None
    with pytest.raises(LookupError):
        service.get_leaderboard(group_id=99, mode="count")

    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    with pytest.raises(ValueError, match="Unsupported leaderboard mode"):
        service.get_leaderboard(group_id=1, mode="alphabetical")
