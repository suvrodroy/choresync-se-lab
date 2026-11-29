"""Unit tests for idempotent demo data seeding and DB migration."""

from pathlib import Path

from app.database import get_connection, init_db
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository
from app.seed import seed_demo_data


def test_seed_demo_data_is_idempotent(tmp_path: Path) -> None:
    db_file = str(tmp_path / "seed_test.db")
    init_db(db_file)

    assert seed_demo_data(db_file) is True
    assert seed_demo_data(db_file) is False

    user_repo = UserRepository(db_file)
    chore_repo = ChoreRepository(db_file)
    users = user_repo.list_users()
    assert [u["username"] for u in users] == ["alice", "bob", "charlie"]

    groups = user_repo.list_groups()
    assert [g["name"] for g in groups] == ["Hall Room 302", "CSE 3206 Project Team"]

    hall_chores = chore_repo.list_chores_by_group(groups[0]["id"])
    titles = {c["title"]: c for c in hall_chores}
    assert "Deep Clean Kitchen" in titles
    assert titles["Wash Dishes"]["completed"] is True
    assert titles["Wipe Stove & Counters"]["completed"] is False
    prereqs = chore_repo.get_prerequisites(titles["Cook Dinner"]["id"])
    assert len(prereqs) == 1
    assert prereqs[0]["title"] == "Wash Rice"


def test_init_db_migrates_missing_password_column(tmp_path: Path) -> None:
    db_file = str(tmp_path / "legacy.db")
    with get_connection(db_file) as conn:
        conn.execute(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT INTO users (username, display_name) VALUES ('legacy', 'Legacy User')"
        )
        conn.commit()

    init_db(db_file)
    with get_connection(db_file) as conn:
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        assert "password" in cols
        pw = conn.execute(
            "SELECT password FROM users WHERE username = 'legacy'"
        ).fetchone()["password"]
        assert pw == "pass123"
