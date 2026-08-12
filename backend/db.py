"""SQLite access layer.

The database path is read from the TASK_TRACKER_DB environment variable on every
call rather than cached at import time. That keeps the test suite able to point
each run at a throwaway file without reloading the application module.
"""

import os
import sqlite3
from contextlib import contextmanager

DEFAULT_DB_PATH = "tasks.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    description TEXT,
    status      TEXT    NOT NULL DEFAULT 'todo',
    priority    TEXT    NOT NULL DEFAULT 'medium',
    assignee    TEXT,
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);
"""

# Columns added after the first release. Existing databases are migrated in
# place by init_db so that a developer pulling this branch does not have to
# delete their tasks.db.
ADDED_COLUMNS = {
    "due_date": "TEXT",
    "tags": "TEXT NOT NULL DEFAULT '[]'",
}


def db_path() -> str:
    return os.environ.get("TASK_TRACKER_DB", DEFAULT_DB_PATH)


@contextmanager
def connection():
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.executescript(SCHEMA)
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
        for column, definition in ADDED_COLUMNS.items():
            if column not in existing:
                conn.execute(f"ALTER TABLE tasks ADD COLUMN {column} {definition}")
