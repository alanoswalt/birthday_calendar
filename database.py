"""SQLite storage and CRUD operations for recurring dates."""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from date_utils import parse_stored_date

APP_NAME = "BirthdayCalendar"
PROJECT_ROOT = Path(__file__).resolve().parent


def default_db_path() -> Path:
    """Return the default SQLite path for source runs vs frozen builds."""
    override = os.environ.get("BIRTHDAY_CALENDAR_DB")
    if override:
        return Path(override).expanduser()

    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support"
        else:
            base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        return base / APP_NAME / "birthdays.db"

    return PROJECT_ROOT / "data" / "birthdays.db"


class EventsDatabase:
    """SQLite persistence layer for birthdays and important recurring dates."""

    def __init__(self, db_path: str | os.PathLike[str] | None = None) -> None:
        resolved = Path(db_path) if db_path is not None else default_db_path()
        self.db_path = os.fspath(resolved)
        self.table_name = "events"
        self.create_or_connect_db()

    def create_or_connect_db(self) -> None:
        """Create the parent directory and events table if they do not exist."""
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        try:
            with sqlite3.connect(self.db_path) as connection:
                connection.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {self.table_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        event_date TEXT NOT NULL,
                        category TEXT NOT NULL DEFAULT 'Birthday',
                        notes TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
        except sqlite3.Error as exc:
            raise RuntimeError(f"Could not initialize database '{self.db_path}'") from exc

    def _validate_record(self, name: str, event_date: str, category: str, notes: str) -> tuple[str, str, str, str]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Name is required.")

        clean_date = event_date.strip()
        parse_stored_date(clean_date)

        clean_category = category.strip() or "Other"
        clean_notes = notes.strip()
        return clean_name, clean_date, clean_category, clean_notes

    def add_event(self, name: str, event_date: str, category: str = "Birthday", notes: str = "") -> int:
        """Insert a new event and return its generated row id."""
        clean_name, clean_date, clean_category, clean_notes = self._validate_record(
            name, event_date, category, notes
        )
        try:
            with sqlite3.connect(self.db_path) as connection:
                cursor = connection.execute(
                    f"""
                    INSERT INTO {self.table_name} (name, event_date, category, notes)
                    VALUES (?, ?, ?, ?)
                    """,
                    (clean_name, clean_date, clean_category, clean_notes),
                )
                return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            raise RuntimeError("Could not save event record") from exc

    def update_event(
        self,
        event_id: int,
        name: str,
        event_date: str,
        category: str = "Birthday",
        notes: str = "",
    ) -> None:
        """Update an existing event identified by event_id."""
        clean_name, clean_date, clean_category, clean_notes = self._validate_record(
            name, event_date, category, notes
        )
        try:
            with sqlite3.connect(self.db_path) as connection:
                cursor = connection.execute(
                    f"""
                    UPDATE {self.table_name}
                    SET name = ?, event_date = ?, category = ?, notes = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (clean_name, clean_date, clean_category, clean_notes, int(event_id)),
                )
                if cursor.rowcount == 0:
                    raise ValueError("Selected event no longer exists.")
        except sqlite3.Error as exc:
            raise RuntimeError("Could not update event record") from exc

    def delete_event(self, event_id: int) -> None:
        """Delete an event identified by event_id."""
        try:
            with sqlite3.connect(self.db_path) as connection:
                cursor = connection.execute(
                    f"DELETE FROM {self.table_name} WHERE id = ?",
                    (int(event_id),),
                )
                if cursor.rowcount == 0:
                    raise ValueError("Selected event no longer exists.")
        except sqlite3.Error as exc:
            raise RuntimeError("Could not delete event record") from exc

    def get_event(self, event_id: int) -> dict[str, object] | None:
        """Fetch one event record by id, or return None if not found."""
        try:
            with sqlite3.connect(self.db_path) as connection:
                connection.row_factory = sqlite3.Row
                row = connection.execute(
                    f"""
                    SELECT id, name, event_date, category, notes
                    FROM {self.table_name}
                    WHERE id = ?
                    """,
                    (int(event_id),),
                ).fetchone()
        except sqlite3.Error as exc:
            raise RuntimeError("Could not read event record") from exc

        return dict(row) if row is not None else None

    def list_events(self, search_query: str = "", category_filter: str = "All") -> list[dict[str, object]]:
        """Fetch events optionally filtered by search text (name/category/notes) and category."""
        clauses: list[str] = []
        params: list[str] = []

        if category_filter and category_filter != "All":
            clauses.append("LOWER(category) = LOWER(?)")
            params.append(category_filter.strip())

        clean_query = search_query.strip()
        if clean_query:
            like = f"%{clean_query}%"
            clauses.append("(name LIKE ? OR category LIKE ? OR notes LIKE ?)")
            params.extend([like, like, like])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT id, name, event_date, category, notes
            FROM {self.table_name}
            {where_sql}
            ORDER BY LOWER(name) ASC
        """

        try:
            with sqlite3.connect(self.db_path) as connection:
                connection.row_factory = sqlite3.Row
                rows = connection.execute(sql, params).fetchall()
        except sqlite3.Error as exc:
            raise RuntimeError("Could not read event records") from exc

        return [dict(row) for row in rows]
