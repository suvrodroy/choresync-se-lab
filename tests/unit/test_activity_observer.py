"""Unit tests for Activity Feed & Unlock Notifications using Observer pattern."""

from unittest.mock import MagicMock

from app.patterns.observer import (
    ActivityLogObserver,
    ChoreEventPublisher,
    ChoreObserver,
    DependencyUnlockObserver,
)
from app.services.chore_service import ChoreService


def test_publisher_notifies_subscribed_observers_and_respects_unsubscribe() -> None:
    obs1 = MagicMock(spec=ChoreObserver)
    obs2 = MagicMock(spec=ChoreObserver)
    publisher = ChoreEventPublisher()
    publisher.subscribe(obs1)
    publisher.subscribe(obs2)
    publisher.unsubscribe(obs1)

    payload = {"event_type": "CHORE_COMPLETED", "chore": {"id": 1}, "actor_id": 2}
    publisher.notify(payload)

    obs1.update.assert_not_called()
    obs2.update.assert_called_once_with(payload)


def test_complete_chore_triggers_activity_and_unlock_observers() -> None:
    mock_chore_repo = MagicMock()
    mock_user_repo = MagicMock()
    mock_activity_repo = MagicMock()

    sweep_chore = {
        "id": 1,
        "group_id": 10,
        "parent_id": None,
        "title": "Sweep floor",
        "description": "",
        "difficulty_points": 2,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }
    sweep_done = {**sweep_chore, "completed": True, "completed_by": 2}
    mop_dependent = {
        "id": 2,
        "group_id": 10,
        "parent_id": None,
        "title": "Mop floor",
        "description": "",
        "difficulty_points": 4,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }
    wax_still_blocked = {
        "id": 3,
        "group_id": 10,
        "parent_id": None,
        "title": "Wax floor",
        "description": "",
        "difficulty_points": 5,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }
    other_incomplete_prereq = {
        "id": 4,
        "group_id": 10,
        "parent_id": None,
        "title": "Move furniture",
        "description": "",
        "difficulty_points": 3,
        "completed": False,
        "created_by": 1,
        "completed_by": None,
    }

    mock_chore_repo.get_chore_by_id.return_value = sweep_chore
    mock_chore_repo.get_sub_chores.return_value = []
    mock_chore_repo.mark_completed.return_value = sweep_done
    mock_chore_repo.get_dependents.return_value = [mop_dependent, wax_still_blocked]
    mock_chore_repo.get_prerequisites.side_effect = lambda cid: {
        2: [sweep_done],
        3: [sweep_done, other_incomplete_prereq],
    }.get(cid, [])

    mock_user_repo.get_group_by_id.return_value = {"id": 10, "name": "Apt 4B", "created_by": 1}
    mock_user_repo.get_user_by_id.return_value = {"id": 2, "username": "bob", "display_name": "Bob"}
    mock_user_repo.is_member.return_value = True

    publisher = ChoreEventPublisher(
        observers=[
            ActivityLogObserver(activity_repo=mock_activity_repo),
            DependencyUnlockObserver(
                chore_repo=mock_chore_repo,
                activity_repo=mock_activity_repo,
            ),
        ]
    )
    service = ChoreService(
        chore_repo=mock_chore_repo,
        user_repo=mock_user_repo,
        publisher=publisher,
    )

    result = service.complete_chore(chore_id=1, completed_by=2)

    assert result["completed"] is True
    assert mock_activity_repo.log_event.call_count == 2

    first_call = mock_activity_repo.log_event.call_args_list[0].kwargs
    assert first_call["group_id"] == 10
    assert first_call["actor_id"] == 2
    assert first_call["chore_id"] == 1
    assert first_call["event_type"] == "CHORE_COMPLETED"

    second_call = mock_activity_repo.log_event.call_args_list[1].kwargs
    assert second_call["group_id"] == 10
    assert second_call["actor_id"] == 2
    assert second_call["chore_id"] == 2
    assert second_call["event_type"] == "UNLOCKED"
    assert "Mop floor" in second_call["message"]
