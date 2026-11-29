"""SQLite database configuration and initialization helpers."""

import os
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path


def get_db_path() -> str:
    """Return the configured SQLite database file path."""
    return os.getenv("DB_PATH", "choresync.db")


@contextmanager
def get_connection(db_path: str | None = None) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with row factory and foreign keys enabled, closing on exit."""
    target_path = db_path or get_db_path()
    conn = sqlite3.connect(target_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Initialize required ChoreSync tables in the SQLite database."""
    target_path = db_path or get_db_path()
    if target_path != ":memory:":
        parent = Path(target_path).parent
        if str(parent) not in ("", "."):
            parent.mkdir(parents=True, exist_ok=True)

    with get_connection(target_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password TEXT NOT NULL DEFAULT 'pass123'
            );

            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                FOREIGN KEY (created_by) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS group_members (
                group_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (group_id, user_id),
                FOREIGN KEY (group_id) REFERENCES groups(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS chores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                parent_id INTEGER NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                difficulty_points INTEGER NOT NULL DEFAULT 1,
                completed INTEGER NOT NULL DEFAULT 0,
                created_by INTEGER NOT NULL,
                completed_by INTEGER NULL,
                FOREIGN KEY (group_id) REFERENCES groups(id),
                FOREIGN KEY (parent_id) REFERENCES chores(id),
                FOREIGN KEY (created_by) REFERENCES users(id),
                FOREIGN KEY (completed_by) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS chore_dependencies (
                chore_id INTEGER NOT NULL,
                depends_on_id INTEGER NOT NULL,
                PRIMARY KEY (chore_id, depends_on_id),
                FOREIGN KEY (chore_id) REFERENCES chores(id),
                FOREIGN KEY (depends_on_id) REFERENCES chores(id)
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                chore_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES groups(id),
                FOREIGN KEY (actor_id) REFERENCES users(id),
                FOREIGN KEY (chore_id) REFERENCES chores(id)
            );
            """
        )
        user_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        if "password" not in user_columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN password TEXT DEFAULT 'pass123'"
            )
        conn.commit()
