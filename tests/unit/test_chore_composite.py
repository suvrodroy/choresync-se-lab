"""Unit tests for CompositeChore pattern and ChoreService using mocked repositories."""

from unittest.mock import MagicMock

import pytest

from app.patterns.composite import ChoreComponent, CompositeChore, SingleChore
from app.services.chore_service import ChoreService


@pytest.fixture
def mock_chore_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def mock_user_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def chore_service(
    mock_chore_repo: MagicMock, mock_user_repo: MagicMock
) -> ChoreService:
    return ChoreService(chore_repo=mock_chore_repo, user_repo=mock_user_repo)


def test_single_chore_component_behavior() -> None:
    leaf = SingleChore(chore_id=1, title="Take out trash", difficulty_points=3, completed=False)
    assert isinstance(leaf, ChoreComponent)
    assert leaf.total_points() == 3
    assert leaf.is_completed() is False

    done_leaf = SingleChore(chore_id=2, title="Wipe counter", difficulty_points=2, completed=True)
    assert done_leaf.total_points() == 2
    assert done_leaf.is_completed() is True


def test_composite_chore_total_points_and_completion() -> None:
    kitchen_cleanup = CompositeChore(chore_id=10, title="Kitchen Deep Clean")
    assert kitchen_cleanup.total_points() == 0
    assert kitchen_cleanup.is_completed() is False

    sub1 = SingleChore(chore_id=11, title="Wash dishes", difficulty_points=4, completed=True)
    sub2 = SingleChore(chore_id=12, title="Mop floor", difficulty_points=6, completed=False)
    kitchen_cleanup.add(sub1)
    kitchen_cleanup.add(sub2)

    assert kitchen_cleanup.total_points() == 10
    assert kitchen_cleanup.is_completed() is False

    sub2_done = SingleChore(chore_id=12, title="Mop floor", difficulty_points=6, completed=True)
    kitchen_cleanup.remove(sub2)
    kitchen_cleanup.add(sub2_done)

    assert kitchen_cleanup.total_points() == 10
    assert kitchen_cleanup.is_completed() is True


def test_nested_composite_chore_aggregation() -> None:
    nested = CompositeChore(chore_id=20, title="Sanitize sink")
    nested.add(SingleChore(chore_id=21, title="Scrub basin", difficulty_points=2, completed=True))
    nested.add(SingleChore(chore_id=22, title="Polish faucet", difficulty_points=1, completed=True))

    root = CompositeChore(chore_id=30, title="Weekend Reset")
    root.add(nested)
    root.add(SingleChore(chore_id=31, title="Vacuum rug", difficulty_points=5, completed=False))

    assert root.total_points() == 8
    assert root.is_completed() is False


def test_create_standalone_chore_with_created_by(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
    mock_user_repo: MagicMock,
) -> None:
    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_user_by_id.return_value = {"id": 1, "username": "alice", "display_name": "Alice"}
    mock_user_repo.is_member.return_value = True
    mock_chore_repo.create_chore.return_value = {
        "id": 100,
        "group_id": 1,
        "parent_id": None,
        "title": "Vacuum living room",
        "description": "Use the cordless vacuum",
        "difficulty_points": 5,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }

    chore = chore_service.create_chore(
        group_id=1,
        title="Vacuum living room",
        created_by=1,
        description="Use the cordless vacuum",
        difficulty_points=5,
    )

    assert chore["id"] == 100
    assert chore["created_by"] == 1
    assert chore["completed"] is False
    mock_chore_repo.create_chore.assert_called_once_with(
        group_id=1,
        title="Vacuum living room",
        created_by=1,
        description="Use the cordless vacuum",
        difficulty_points=5,
        parent_id=None,
    )


def test_create_chore_non_member_raises(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
    mock_user_repo: MagicMock,
) -> None:
    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_user_by_id.return_value = {"id": 2, "username": "bob", "display_name": "Bob"}
    mock_user_repo.is_member.return_value = False

    with pytest.raises(ValueError, match="not a member"):
        chore_service.create_chore(group_id=1, title="Take out trash", created_by=2)

    mock_chore_repo.create_chore.assert_not_called()


def test_complete_chore_by_another_member(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
    mock_user_repo: MagicMock,
) -> None:
    mock_chore_repo.get_chore_by_id.return_value = {
        "id": 100,
        "group_id": 1,
        "parent_id": None,
        "title": "Vacuum living room",
        "description": "",
        "difficulty_points": 5,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }
    mock_chore_repo.get_sub_chores.return_value = []
    mock_user_repo.get_user_by_id.return_value = {"id": 2, "username": "bob", "display_name": "Bob"}
    mock_user_repo.is_member.return_value = True
    mock_chore_repo.mark_completed.return_value = {
        "id": 100,
        "group_id": 1,
        "parent_id": None,
        "title": "Vacuum living room",
        "description": "",
        "difficulty_points": 5,
        "completed": True,
        "created_by": 1,
        "completed_by": 2,
    }

    updated = chore_service.complete_chore(chore_id=100, completed_by=2)

    assert updated["completed"] is True
    assert updated["created_by"] == 1
    assert updated["completed_by"] == 2
    mock_chore_repo.mark_completed.assert_called_once_with(100, 2)


def test_service_builds_composite_summary_from_sub_chores(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
) -> None:
    parent = {
        "id": 50,
        "group_id": 1,
        "parent_id": None,
        "title": "Bathroom Cleaning",
        "description": "Full bathroom reset",
        "difficulty_points": 1,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }
    sub1 = {
        "id": 51,
        "group_id": 1,
        "parent_id": 50,
        "title": "Scrub tub",
        "description": "",
        "difficulty_points": 4,
        "completed": True,
        "created_by": 1,
        "completed_by": 2,
    }
    sub2 = {
        "id": 52,
        "group_id": 1,
        "parent_id": 50,
        "title": "Clean mirror",
        "description": "",
        "difficulty_points": 2,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }

    def get_by_id(cid: int) -> dict | None:
        return {50: parent, 51: sub1, 52: sub2}.get(cid)

    def get_subs(pid: int) -> list[dict]:
        return [sub1, sub2] if pid == 50 else []

    mock_chore_repo.get_chore_by_id.side_effect = get_by_id
    mock_chore_repo.get_sub_chores.side_effect = get_subs

    summary = chore_service.get_chore_summary(50)

    assert summary["id"] == 50
    assert summary["total_points"] == 6
    assert summary["is_completed"] is False
    assert len(summary["sub_chores"]) == 2
