"""Unit tests for UserService using mocked UserRepository."""

from unittest.mock import MagicMock

import pytest

from app.services.user_service import UserService


@pytest.fixture
def mock_user_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def user_service(mock_user_repo: MagicMock) -> UserService:
    return UserService(user_repo=mock_user_repo)


def test_create_user_success(user_service: UserService, mock_user_repo: MagicMock) -> None:
    mock_user_repo.get_user_by_username.return_value = None
    mock_user_repo.create_user.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice Smith",
    }

    created = user_service.create_user("alice", "Alice Smith")

    assert created["id"] == 1
    assert created["username"] == "alice"
    assert created["display_name"] == "Alice Smith"
    mock_user_repo.get_user_by_username.assert_called_once_with("alice")
    mock_user_repo.create_user.assert_called_once_with("alice", "Alice Smith")


def test_create_user_duplicate_username_raises(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_user_by_username.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice Smith",
    }

    with pytest.raises(ValueError, match="already exists"):
        user_service.create_user("alice", "Alice Two")

    mock_user_repo.create_user.assert_not_called()


def test_create_user_blank_fields_raise(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    with pytest.raises(ValueError):
        user_service.create_user("   ", "Alice")

    with pytest.raises(ValueError):
        user_service.create_user("alice", "")


def test_create_group_success_adds_creator_as_member(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_user_by_id.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice",
    }
    mock_user_repo.create_group.return_value = {
        "id": 10,
        "name": "Apartment 4B",
        "created_by": 1,
    }
    mock_user_repo.add_member.return_value = {"group_id": 10, "user_id": 1}

    group = user_service.create_group("Apartment 4B", created_by=1)

    assert group["id"] == 10
    assert group["name"] == "Apartment 4B"
    assert group["created_by"] == 1
    mock_user_repo.create_group.assert_called_once_with("Apartment 4B", 1)
    mock_user_repo.add_member.assert_called_once_with(10, 1)


def test_create_group_missing_creator_raises(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_user_by_id.return_value = None

    with pytest.raises(LookupError):
        user_service.create_group("Apartment 4B", created_by=999)

    mock_user_repo.create_group.assert_not_called()


def test_add_member_to_group_success(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_group_by_id.return_value = {
        "id": 10,
        "name": "Apartment 4B",
        "created_by": 1,
    }
    mock_user_repo.get_user_by_id.return_value = {
        "id": 2,
        "username": "bob",
        "display_name": "Bob",
    }
    mock_user_repo.is_member.return_value = False
    mock_user_repo.add_member.return_value = {"group_id": 10, "user_id": 2}

    membership = user_service.add_member_to_group(group_id=10, user_id=2)

    assert membership == {"group_id": 10, "user_id": 2}
    mock_user_repo.add_member.assert_called_once_with(10, 2)


def test_add_member_missing_group_or_user_raises(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_group_by_id.return_value = None
    with pytest.raises(LookupError):
        user_service.add_member_to_group(group_id=99, user_id=2)

    mock_user_repo.get_group_by_id.return_value = {
        "id": 10,
        "name": "Apartment 4B",
        "created_by": 1,
    }
    mock_user_repo.get_user_by_id.return_value = None
    with pytest.raises(LookupError):
        user_service.add_member_to_group(group_id=10, user_id=999)


def test_add_member_duplicate_raises(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_group_by_id.return_value = {
        "id": 10,
        "name": "Apartment 4B",
        "created_by": 1,
    }
    mock_user_repo.get_user_by_id.return_value = {
        "id": 2,
        "username": "bob",
        "display_name": "Bob",
    }
    mock_user_repo.is_member.return_value = True

    with pytest.raises(ValueError, match="already a member"):
        user_service.add_member_to_group(group_id=10, user_id=2)

    mock_user_repo.add_member.assert_not_called()


def test_register_and_authenticate_user_success(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_user_by_username.return_value = None
    mock_user_repo.create_user.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice",
    }

    registered = user_service.register_user("alice", "Alice", "secret123")
    assert registered["username"] == "alice"
    mock_user_repo.create_user.assert_called_once_with(
        "alice", "Alice", password="secret123"
    )

    mock_user_repo.get_user_by_username.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice",
        "password": "secret123",
    }
    authed = user_service.authenticate_user("alice", "secret123")
    assert authed == {"id": 1, "username": "alice", "display_name": "Alice"}

    with pytest.raises(ValueError, match="Invalid username or password"):
        user_service.authenticate_user("alice", "wrongpass")


def test_get_groups_for_user_returns_groups_or_raises(
    user_service: UserService, mock_user_repo: MagicMock
) -> None:
    mock_user_repo.get_user_by_id.return_value = None
    with pytest.raises(LookupError):
        user_service.get_groups_for_user(999)

    mock_user_repo.get_user_by_id.return_value = {
        "id": 1,
        "username": "alice",
        "display_name": "Alice",
    }
    mock_user_repo.get_groups_for_user.return_value = [
        {"id": 1, "name": "Room 302", "created_by": 1, "member_count": 2}
    ]
    groups = user_service.get_groups_for_user(1)
    assert len(groups) == 1
    assert groups[0]["name"] == "Room 302"
