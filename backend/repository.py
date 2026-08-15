"""Data access for tasks.

Keeping SQL in one module means the route handlers never build queries, and the
filter logic has a single place to be tested from.
"""

import json
from datetime import date, datetime, timezone
from typing import Any, Optional

from backend import db
from backend.models import (
    ALLOWED_TRANSITIONS,
    Priority,
    Status,
    TaskCreate,
    TaskUpdate,
    ensure_valid_transition,
)

TASK_COLUMNS = (
    "id, title, description, status, priority, assignee, due_date, tags, "
    "created_at, updated_at"
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today() -> str:
    return date.today().isoformat()


def _row_to_dict(row) -> dict[str, Any]:
    """Add the derived is_overdue flag.

    Overdue is computed here rather than in the browser so that the ?overdue
    filter and the card badge can never disagree. A task counts as overdue when
    it has a due date in the past and has not reached the done column.
    """
    task = dict(row)
    task["tags"] = json.loads(task.get("tags") or "[]")
    due_date = task.get("due_date")
    task["is_overdue"] = bool(
        due_date and due_date < _today() and task["status"] != "done"
    )
    # The legal next steps are derived from the same rule the update gate enforces,
    # so the frontend can show only reachable statuses without restating the rule.
    task["allowed_transitions"] = [
        status.value for status in ALLOWED_TRANSITIONS[Status(task["status"])]
    ]
    return task


def create(payload: TaskCreate) -> dict[str, Any]:
    timestamp = _now()
    with db.connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO tasks
                (title, description, status, priority, assignee, due_date, tags,
                 created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.description,
                payload.status.value,
                payload.priority.value,
                payload.assignee,
                payload.due_date.isoformat() if payload.due_date else None,
                json.dumps(payload.tags),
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
    overdue: Optional[bool] = None,
    tags: Optional[list[str]] = None,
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
    if overdue is not None:
        # ISO-8601 dates sort correctly as text, so a string comparison is a
        # valid date comparison here and keeps the filter in SQL.
        condition = "(due_date IS NOT NULL AND due_date < ? AND status != 'done')"
        clauses.append(condition if overdue else f"NOT {condition}")
        params.append(_today())

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT {TASK_COLUMNS} FROM tasks {where} ORDER BY id"

    with db.connection() as conn:
        rows = conn.execute(query, params).fetchall()
    results = [_row_to_dict(row) for row in rows]

    # Tag matching happens in Python rather than SQL. SQLite has no array type,
    # so the alternative was either LIKE against the raw JSON (which would match
    # substrings of other tags) or a normalised tag table (out of scope for this
    # sprint). Board-sized result sets make the cost irrelevant.
    if tags:
        wanted = {tag.strip().lower() for tag in tags if tag.strip()}
        results = [task for task in results if wanted.issubset(set(task["tags"]))]

    return results


def _to_sql(value: Any) -> Any:
    if isinstance(value, list):
        return json.dumps(value)
    if isinstance(value, date):
        return value.isoformat()
    if hasattr(value, "value"):  # Enum
        return value.value
    return value


def update(task_id: int, payload: TaskUpdate) -> Optional[dict[str, Any]]:
    existing = get(task_id)
    if existing is None:
        return None

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return existing

    if payload.status is not None:
        # The transition rule needs the current status, which the schema
        # validators never see, so it is checked here at the single update gate.
        ensure_valid_transition(Status(existing["status"]), payload.status)

    assignments: list[str] = []
    params: list[Any] = []
    for field, value in changes.items():
        assignments.append(f"{field} = ?")
        params.append(_to_sql(value))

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
