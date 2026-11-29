"""SQLite repository for users, groups, and group memberships."""

from app.database import get_connection


class UserRepository:
    """Data access layer for users and household groups."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path

    def create_user(
        self, username: str, display_name: str, password: str = "pass123"
    ) -> dict:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, display_name, password) VALUES (?, ?, ?)",
                (username, display_name, password),
            )
            conn.commit()
            row = conn.execute(
                "SELECT id, username, display_name FROM users WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return dict(row)

    def get_user_by_id(self, user_id: int) -> dict | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, display_name FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_username(self, username: str) -> dict | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, username, display_name, password FROM users WHERE username = ?",
                (username,),
            ).fetchone()
            return dict(row) if row else None

    def list_users(self) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, username, display_name FROM users ORDER BY id"
            ).fetchall()
            return [dict(row) for row in rows]

    def create_group(self, name: str, created_by: int) -> dict:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO groups (name, created_by) VALUES (?, ?)",
                (name, created_by),
            )
            conn.commit()
            row = conn.execute(
                "SELECT id, name, created_by FROM groups WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return dict(row)

    def get_group_by_id(self, group_id: int) -> dict | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, name, created_by FROM groups WHERE id = ?",
                (group_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_groups(self) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, name, created_by FROM groups ORDER BY id"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_groups_for_user(self, user_id: int) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT g.id, g.name, g.created_by,
                       (
                           SELECT COUNT(*)
                           FROM group_members gm_all
                           WHERE gm_all.group_id = g.id
                       ) AS member_count
                FROM groups g
                INNER JOIN group_members gm ON gm.group_id = g.id
                WHERE gm.user_id = ?
                ORDER BY g.id
                """,
                (user_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def add_member(self, group_id: int, user_id: int) -> dict:
        with get_connection(self.db_path) as conn:
            conn.execute(
                "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
                (group_id, user_id),
            )
            conn.commit()
            return {"group_id": group_id, "user_id": user_id}

    def is_member(self, group_id: int, user_id: int) -> bool:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
                (group_id, user_id),
            ).fetchone()
            return row is not None

    def get_group_members(self, group_id: int) -> list[dict]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT u.id, u.username, u.display_name
                FROM users u
                INNER JOIN group_members gm ON gm.user_id = u.id
                WHERE gm.group_id = ?
                ORDER BY u.id
                """,
                (group_id,),
            ).fetchall()
            return [dict(row) for row in rows]
