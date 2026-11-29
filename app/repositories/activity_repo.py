"""SQLite repository for chore activity logs and unlock notifications."""

from app.database import get_connection


class ActivityRepository:
    """Data access layer for group activity feed records."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    def log_event(
        self,
        group_id: int,
        actor_id: int,
        chore_id: int,
        event_type: str,
        message: str,
    ) -> dict:
        """Persist an activity log entry and return the stored record."""
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO activity_logs (group_id, actor_id, chore_id, event_type, message)
                VALUES (?, ?, ?, ?, ?)
                """,
                (group_id, actor_id, chore_id, event_type, message),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, group_id, actor_id, chore_id, event_type, message, created_at
                FROM activity_logs
                WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
            return dict(row)

    def list_group_activity(self, group_id: int) -> list[dict]:
        """Return activity events for a group ordered newest-first."""
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, group_id, actor_id, chore_id, event_type, message, created_at
                FROM activity_logs
                WHERE group_id = ?
                ORDER BY id DESC
                """,
                (group_id,),
            ).fetchall()
            return [dict(row) for row in rows]
