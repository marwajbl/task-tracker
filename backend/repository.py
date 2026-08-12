"""Data access for tasks.

Keeping SQL in one module means the route handlers never build queries, and the
filter logic has a single place to be tested from.
"""

from datetime import datetime, timezone
from typing import Any, Optional

from backend import db
from backend.models import Priority, Status, TaskCreate, TaskUpdate

TASK_COLUMNS = (
    "id, title, description, status, priority, assignee, created_at, updated_at"
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_to_dict(row) -> dict[str, Any]:
    return dict(row)


def create(payload: TaskCreate) -> dict[str, Any]:
    timestamp = _now()
    with db.connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO tasks
                (title, description, status, priority, assignee, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.description,
                payload.status.value,
                payload.priority.value,
                payload.assignee,
                timestamp,
                timestamp,
            ),
        )
        new_id = cursor.lastrowid
    return get(new_id)


def get(task_id: int) -> Optional[dict[str, Any]]:
    with db.connection() as conn:
        row = conn.execute(
            f"SELECT {TASK_COLUMNS} FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def list_tasks(
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
    assignee: Optional[str] = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if status is not None:
        clauses.append("status = ?")
        params.append(status.value)
    if priority is not None:
        clauses.append("priority = ?")
        params.append(priority.value)
    if assignee:
        clauses.append("LOWER(assignee) = ?")
        params.append(assignee.strip().lower())

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT {TASK_COLUMNS} FROM tasks {where} ORDER BY id"

    with db.connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(row) for row in rows]


def update(task_id: int, payload: TaskUpdate) -> Optional[dict[str, Any]]:
    existing = get(task_id)
    if existing is None:
        return None

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return existing

    assignments: list[str] = []
    params: list[Any] = []
    for field, value in changes.items():
        assignments.append(f"{field} = ?")
        params.append(value.value if hasattr(value, "value") else value)

    assignments.append("updated_at = ?")
    params.append(_now())
    params.append(task_id)

    with db.connection() as conn:
        conn.execute(
            f"UPDATE tasks SET {', '.join(assignments)} WHERE id = ?", params
        )
    return get(task_id)


def delete(task_id: int) -> bool:
    with db.connection() as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0
