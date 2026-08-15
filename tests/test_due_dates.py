"""Feature 1: due dates and the overdue filter.

The overdue rule under test: a task is overdue when it has a due date strictly
before today and its status is not done. Dates are computed relative to
date.today() rather than hardcoded so the suite does not rot.
"""

from datetime import date, timedelta

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()
TODAY = date.today().isoformat()
TOMORROW = (date.today() + timedelta(days=1)).isoformat()


def test_create_task_accepts_a_due_date(client):
    body = client.post(
        "/api/tasks", json={"title": "Send the invoice", "due_date": TOMORROW}
    ).json()

    assert body["due_date"] == TOMORROW
    assert body["is_overdue"] is False


def test_due_date_is_optional(client, make_task):
    body = make_task(title="No deadline")

    assert body["due_date"] is None
    assert body["is_overdue"] is False


def test_create_task_rejects_a_malformed_due_date(client):
    response = client.post(
        "/api/tasks", json={"title": "Send the invoice", "due_date": "16-08-2026"}
    )

    assert response.status_code == 422


def test_create_task_rejects_an_impossible_calendar_date(client):
    response = client.post(
        "/api/tasks", json={"title": "Send the invoice", "due_date": "2026-02-30"}
    )

    assert response.status_code == 422


def test_past_due_date_is_allowed_and_flagged_overdue(client, make_task):
    body = make_task(title="Chase the supplier", due_date=YESTERDAY)

    assert body["due_date"] == YESTERDAY
    assert body["is_overdue"] is True


def test_a_task_due_today_is_not_yet_overdue(client, make_task):
    assert make_task(title="Due today", due_date=TODAY)["is_overdue"] is False


def test_completing_a_task_clears_the_overdue_flag(client, make_task):
    task = make_task(title="Late but finished", due_date=YESTERDAY)
    assert task["is_overdue"] is True

    # Reaching done is a two-step walk under the forward-only transition rule.
    client.patch(f"/api/tasks/{task['id']}", json={"status": "in_progress"})
    updated = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "done"}
    ).json()

    assert updated["is_overdue"] is False


def test_due_date_can_be_updated(client, make_task):
    task = make_task(title="Moving target", due_date=YESTERDAY)

    updated = client.patch(
        f"/api/tasks/{task['id']}", json={"due_date": TOMORROW}
    ).json()

    assert updated["due_date"] == TOMORROW
    assert updated["is_overdue"] is False


def test_due_date_can_be_cleared_by_sending_null(client, make_task):
    task = make_task(title="Deadline dropped", due_date=YESTERDAY)

    updated = client.patch(f"/api/tasks/{task['id']}", json={"due_date": None}).json()

    assert updated["due_date"] is None
    assert updated["is_overdue"] is False


def test_overdue_filter_returns_only_overdue_tasks(client, make_task):
    make_task(title="Late", due_date=YESTERDAY)
    make_task(title="Upcoming", due_date=TOMORROW)
    make_task(title="Undated")
    make_task(title="Late but done", due_date=YESTERDAY, status="done")

    response = client.get("/api/tasks", params={"overdue": "true"})

    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["Late"]


def test_overdue_false_excludes_overdue_tasks(client, make_task):
    make_task(title="Late", due_date=YESTERDAY)
    make_task(title="Upcoming", due_date=TOMORROW)
    make_task(title="Undated")

    titles = [
        task["title"]
        for task in client.get("/api/tasks", params={"overdue": "false"}).json()
    ]

    assert titles == ["Upcoming", "Undated"]


def test_overdue_filter_combines_with_priority(client, make_task):
    make_task(title="Late and urgent", due_date=YESTERDAY, priority="high")
    make_task(title="Late and minor", due_date=YESTERDAY, priority="low")

    titles = [
        task["title"]
        for task in client.get(
            "/api/tasks", params={"overdue": "true", "priority": "high"}
        ).json()
    ]

    assert titles == ["Late and urgent"]


def test_invalid_overdue_value_returns_422(client):
    assert client.get("/api/tasks", params={"overdue": "maybe"}).status_code == 422
