"""Unit tests for chore prerequisite dependencies using mocked ChoreRepository."""

from unittest.mock import MagicMock

import pytest

from app.services.chore_service import (
    ChoreService,
    CircularDependencyError,
    PrerequisiteNotMetError,
)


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


def _make_chore(
    chore_id: int,
    title: str,
    group_id: int = 1,
    completed: bool = False,
    created_by: int = 1,
    completed_by: int | None = None,
) -> dict:
    return {
        "id": chore_id,
        "group_id": group_id,
        "parent_id": None,
        "title": title,
        "description": "",
        "difficulty_points": 3,
        "completed": completed,
        "created_by": created_by,
        "completed_by": completed_by,
    }


def test_add_valid_prerequisite_link(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
) -> None:
    chore_mop = _make_chore(2, "Mop floor")
    chore_sweep = _make_chore(1, "Sweep floor")
    mock_chore_repo.get_chore_by_id.side_effect = lambda cid: {
        1: chore_sweep,
        2: chore_mop,
    }.get(cid)
    mock_chore_repo.get_prerequisites.return_value = []
    mock_chore_repo.add_dependency.return_value = {
        "chore_id": 2,
        "depends_on_id": 1,
    }

    link = chore_service.add_dependency(chore_id=2, depends_on_id=1)

    assert link == {"chore_id": 2, "depends_on_id": 1}
    mock_chore_repo.add_dependency.assert_called_once_with(2, 1)


def test_complete_chore_raises_when_prerequisite_incomplete(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
    mock_user_repo: MagicMock,
) -> None:
    chore_sweep = _make_chore(1, "Sweep floor", completed=False)
    chore_mop = _make_chore(2, "Mop floor", completed=False)
    mock_chore_repo.get_chore_by_id.return_value = chore_mop
    mock_chore_repo.get_sub_chores.return_value = []
    mock_chore_repo.get_prerequisites.return_value = [chore_sweep]
    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_user_by_id.return_value = {"id": 2, "username": "bob", "display_name": "Bob"}
    mock_user_repo.is_member.return_value = True

    with pytest.raises(PrerequisiteNotMetError):
        chore_service.complete_chore(chore_id=2, completed_by=2)

    mock_chore_repo.mark_completed.assert_not_called()


def test_complete_chore_succeeds_once_prerequisite_completed(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
    mock_user_repo: MagicMock,
) -> None:
    chore_sweep_done = _make_chore(1, "Sweep floor", completed=True, completed_by=1)
    chore_mop = _make_chore(2, "Mop floor", completed=False)
    chore_mop_done = _make_chore(2, "Mop floor", completed=True, completed_by=2)

    mock_chore_repo.get_chore_by_id.return_value = chore_mop
    mock_chore_repo.get_sub_chores.return_value = []
    mock_chore_repo.get_prerequisites.return_value = [chore_sweep_done]
    mock_user_repo.get_group_by_id.return_value = {"id": 1, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_user_by_id.return_value = {"id": 2, "username": "bob", "display_name": "Bob"}
    mock_user_repo.is_member.return_value = True
    mock_chore_repo.mark_completed.return_value = chore_mop_done

    result = chore_service.complete_chore(chore_id=2, completed_by=2)

    assert result["completed"] is True
    assert result["completed_by"] == 2
    mock_chore_repo.mark_completed.assert_called_once_with(2, 2)


def test_add_dependency_self_cycle_raises(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
) -> None:
    chore_a = _make_chore(1, "Sweep floor")
    mock_chore_repo.get_chore_by_id.return_value = chore_a
    mock_chore_repo.get_prerequisites.return_value = []

    with pytest.raises(CircularDependencyError):
        chore_service.add_dependency(chore_id=1, depends_on_id=1)

    mock_chore_repo.add_dependency.assert_not_called()


def test_add_dependency_direct_cycle_raises(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
) -> None:
    chore_a = _make_chore(1, "Sweep floor")
    chore_b = _make_chore(2, "Mop floor")
    mock_chore_repo.get_chore_by_id.side_effect = lambda cid: {
        1: chore_a,
        2: chore_b,
    }.get(cid)
    # Existing link: A (1) depends on B (2). Adding B (2) -> A (1) forms A -> B -> A.
    mock_chore_repo.get_prerequisites.side_effect = lambda cid: {
        1: [chore_b],
        2: [],
    }.get(cid, [])

    with pytest.raises(CircularDependencyError):
        chore_service.add_dependency(chore_id=2, depends_on_id=1)

    mock_chore_repo.add_dependency.assert_not_called()


def test_add_dependency_transitive_cycle_raises(
    chore_service: ChoreService,
    mock_chore_repo: MagicMock,
) -> None:
    chore_a = _make_chore(1, "Task A")
    chore_b = _make_chore(2, "Task B")
    chore_c = _make_chore(3, "Task C")
    mock_chore_repo.get_chore_by_id.side_effect = lambda cid: {
        1: chore_a,
        2: chore_b,
        3: chore_c,
    }.get(cid)
    # Existing chain: A (1) -> B (2) -> C (3). Adding C (3) -> A (1) forms A -> B -> C -> A.
    mock_chore_repo.get_prerequisites.side_effect = lambda cid: {
        1: [chore_b],
        2: [chore_c],
        3: [],
    }.get(cid, [])

    with pytest.raises(CircularDependencyError):
        chore_service.add_dependency(chore_id=3, depends_on_id=1)

    mock_chore_repo.add_dependency.assert_not_called()
