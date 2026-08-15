"""Status transitions: forward-only, single-step.

Contract under test: a task advances todo -> in_progress -> done, one column at a
time. Setting a status to its current value is a no-op. Every other change --
skipping a step or moving backwards -- is rejected with 422 and leaves the task
untouched. Creating a task with any status is unaffected; only transitions are
constrained.

Tasks are seeded straight into their starting status, which is allowed on create
and keeps each case to a single PATCH under test.
"""

import pytest

ALLOWED = [("todo", "in_progress"), ("in_progress", "done")]

REJECTED = [
    ("todo", "done"),          # skips a step
    ("in_progress", "todo"),   # backwards
    ("done", "in_progress"),   # backwards
    ("done", "todo"),          # backwards, skipping
]

STATUSES = ["todo", "in_progress", "done"]


@pytest.mark.parametrize("current, new", ALLOWED)
def test_allowed_transitions_succeed(client, make_task, current, new):
    task = make_task(title="Advance me", status=current)

    response = client.patch(f"/api/tasks/{task['id']}", json={"status": new})

    assert response.status_code == 200, response.text
    assert response.json()["status"] == new


@pytest.mark.parametrize("current, new", REJECTED)
def test_rejected_transitions_return_422_naming_both_statuses(
    client, make_task, current, new
):
    task = make_task(title="Hold still", status=current)

    response = client.patch(f"/api/tasks/{task['id']}", json={"status": new})

    assert response.status_code == 422
    # The message must name both ends of the attempted move. It deliberately does
    # not enumerate the whole flow, so this genuinely checks the two are present.
    detail = response.json()["detail"]
    assert current in detail
    assert new in detail


@pytest.mark.parametrize("current, new", REJECTED)
def test_rejected_transition_leaves_the_task_unchanged(
    client, make_task, current, new
):
    task = make_task(title="Hold still", status=current)

    client.patch(f"/api/tasks/{task['id']}", json={"status": new})

    refetched = client.get(f"/api/tasks/{task['id']}").json()
    assert refetched["status"] == current


@pytest.mark.parametrize("status", STATUSES)
def test_setting_status_to_its_current_value_is_a_noop(client, make_task, status):
    task = make_task(title="Same again", status=status)

    response = client.patch(f"/api/tasks/{task['id']}", json={"status": status})

    assert response.status_code == 200, response.text
    assert response.json()["status"] == status
