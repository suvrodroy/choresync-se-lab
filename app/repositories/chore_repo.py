"""SQLite repository for standalone and nested chores."""

from app.database import get_connection


class ChoreRepository:
    """Data access layer for chores."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    @staticmethod
    def _normalize_row(row) -> dict:
        data = dict(row)
        data["completed"] = bool(data["completed"])
        return data

    def create_chore(
        self,
        group_id: int,
        title: str,
        created_by: int,
        description: str = "",
        difficulty_points: int = 1,
        parent_id: int | None = None,
    ) -> dict:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO chores (
                    group_id, parent_id, title, description,
                    difficulty_points, completed, created_by, completed_by
                ) VALUES (?, ?, ?, ?, ?, 0, ?, NULL)
                """,
                (group_id, parent_id, title, description, difficulty_points, created_by),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, group_id, parent_id, title, description,
                       difficulty_points, completed, created_by, completed_by
                FROM chores WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
            return self._normalize_row(row)

    def get_chore_by_id(self, chore_id: int) -> dict | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, group_id, parent_id, title, description,
                       difficulty_points, completed, created_by, completed_by
                FROM chores WHERE id = ?
                """,
                (chore_id,),
            ).fetchone()
            return self._normalize_row(row) if row else None

    def list_chores_by_group(self, group_id: int) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, group_id, parent_id, title, description,
                       difficulty_points, completed, created_by, completed_by
                FROM chores WHERE group_id = ? ORDER BY id
                """,
                (group_id,),
            ).fetchall()
            return [self._normalize_row(row) for row in rows]

    def get_sub_chores(self, parent_id: int) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, group_id, parent_id, title, description,
                       difficulty_points, completed, created_by, completed_by
                FROM chores WHERE parent_id = ? ORDER BY id
                """,
                (parent_id,),
            ).fetchall()
            return [self._normalize_row(row) for row in rows]

    def mark_completed(self, chore_id: int, completed_by: int) -> dict | None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                UPDATE chores
                SET completed = 1, completed_by = ?
                WHERE id = ?
                """,
                (completed_by, chore_id),
            )
            conn.commit()
            row = conn.execute(
                """
                SELECT id, group_id, parent_id, title, description,
                       difficulty_points, completed, created_by, completed_by
                FROM chores WHERE id = ?
                """,
                (chore_id,),
            ).fetchone()
            return self._normalize_row(row) if row else None
