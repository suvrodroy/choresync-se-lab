"""SQLite database configuration and initialization helpers."""

import sqlite3


def get_db_path() -> str:
    """Return the configured SQLite database file path."""
    raise NotImplementedError("get_db_path is not implemented yet")


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    raise NotImplementedError("get_connection is not implemented yet")


def init_db(db_path: str | None = None) -> None:
    """Initialize required ChoreSync tables in the SQLite database."""
    raise NotImplementedError("init_db is not implemented yet")
