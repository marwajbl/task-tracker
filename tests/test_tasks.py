"""Base suite: CRUD and the filters that existed before the mid-course features."""

from app.models import MAX_ASSIGNEE_LENGTH, MAX_DESCRIPTION_LENGTH


def test_create_task_returns_201_and_defaults(client):
    response = client.post("/api/tasks", json={"title": "Draft the release notes"})

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Draft the release notes"
    assert body["status"] == "todo"
    assert body["priority"] == "medium"
    assert body["id"] > 0


def test_create_task_trims_whitespace(client):
    body = client.post(
        "/api/tasks", json={"title": "  Review the PR  ", "assignee": "  Ali  "}
    ).json()

    assert body["title"] == "Review the PR"
    assert body["assignee"] == "Ali"


def test_create_task_rejects_blank_title(client):
    response = client.post("/api/tasks", json={"title": "   "})

    assert response.status_code == 422


def test_create_task_rejects_unknown_status(client):
    response = client.post(
        "/api/tasks", json={"title": "Ship it", "status": "almost_done"}
    )

    assert response.status_code == 422


def test_list_tasks_returns_tasks_in_id_order(client, make_task):
    make_task(title="First")
    make_task(title="Second")

    titles = [task["title"] for task in client.get("/api/tasks").json()]

    assert titles == ["First", "Second"]


def test_list_tasks_filters_by_status(client, make_task):
    make_task(title="Backlog item")
    make_task(title="Active item", status="in_progress")

    response = client.get("/api/tasks", params={"status": "in_progress"})

    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["Active item"]


def test_list_tasks_returns_empty_list_when_nothing_matches(client, make_task):
    make_task(title="Backlog item")

    response = client.get("/api/tasks", params={"status": "done"})

    assert response.status_code == 200
    assert response.json() == []


def test_get_missing_task_returns_404(client):
    assert client.get("/api/tasks/9999").status_code == 404


def test_patch_updates_only_the_supplied_fields(client, make_task):
    task = make_task(title="Original title", priority="high")

    # in_progress is the one legal step from the default todo status.
    updated = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "in_progress"}
    ).json()

    assert updated["status"] == "in_progress"
    assert updated["title"] == "Original title"
    assert updated["priority"] == "high"


def test_patch_rejects_blank_title(client, make_task):
    task = make_task()

    response = client.patch(f"/api/tasks/{task['id']}", json={"title": ""})

    assert response.status_code == 422


def test_delete_removes_the_task(client, make_task):
    task = make_task()

    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert client.get(f"/api/tasks/{task['id']}").status_code == 404


def test_delete_missing_task_returns_404(client):
    assert client.delete("/api/tasks/9999").status_code == 404


def test_create_rejects_an_overlong_description(client):
    response = client.post(
        "/api/tasks",
        json={"title": "x", "description": "d" * (MAX_DESCRIPTION_LENGTH + 1)},
    )

    assert response.status_code == 422


def test_create_rejects_an_overlong_assignee(client):
    response = client.post(
        "/api/tasks",
        json={"title": "x", "assignee": "a" * (MAX_ASSIGNEE_LENGTH + 1)},
    )

    assert response.status_code == 422


def test_patch_rejects_an_overlong_description(client, make_task):
    task = make_task()

    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"description": "d" * (MAX_DESCRIPTION_LENGTH + 1)},
    )

    assert response.status_code == 422


def test_patch_rejects_an_overlong_assignee(client, make_task):
    task = make_task()

    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"assignee": "a" * (MAX_ASSIGNEE_LENGTH + 1)},
    )

    assert response.status_code == 422


def test_description_and_assignee_at_the_maximum_are_accepted(client):
    response = client.post(
        "/api/tasks",
        json={
            "title": "x",
            "description": "d" * MAX_DESCRIPTION_LENGTH,
            "assignee": "a" * MAX_ASSIGNEE_LENGTH,
        },
    )

    assert response.status_code == 201
