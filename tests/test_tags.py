"""Feature 2: tags.

Contract under test: tags are trimmed, lowercased and de-duplicated; blank tags
and over-long tags are rejected; at most five per task; ?tag is repeatable and
narrows with AND semantics.
"""

from backend.models import MAX_TAG_LENGTH, MAX_TAGS


def test_create_task_with_tags(client, make_task):
    body = make_task(title="Fix the export", tags=["billing", "urgent"])

    assert body["tags"] == ["billing", "urgent"]


def test_tags_default_to_an_empty_list(client, make_task):
    assert make_task(title="Untagged")["tags"] == []


def test_tags_are_trimmed_lowercased_and_deduplicated(client, make_task):
    body = make_task(title="Messy input", tags=["  Billing ", "billing", "URGENT"])

    assert body["tags"] == ["billing", "urgent"]


def test_create_task_rejects_a_blank_tag(client):
    response = client.post("/api/tasks", json={"title": "Fix it", "tags": ["   "]})

    assert response.status_code == 422


def test_create_task_rejects_an_overlong_tag(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Fix it", "tags": ["t" * (MAX_TAG_LENGTH + 1)]},
    )

    assert response.status_code == 422


def test_create_task_rejects_too_many_tags(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Fix it", "tags": [f"tag{n}" for n in range(MAX_TAGS + 1)]},
    )

    assert response.status_code == 422


def test_deduplication_happens_before_the_maximum_is_enforced(client, make_task):
    """Six values that collapse to two tags must be accepted, not rejected."""
    body = make_task(title="Repeated", tags=["a", "A", "a ", "b", "B", " b"])

    assert body["tags"] == ["a", "b"]


def test_tags_can_be_replaced_by_patch(client, make_task):
    task = make_task(title="Retag me", tags=["billing"])

    updated = client.patch(
        f"/api/tasks/{task['id']}", json={"tags": ["shipping", "urgent"]}
    ).json()

    assert updated["tags"] == ["shipping", "urgent"]


def test_tags_survive_an_unrelated_update(client, make_task):
    task = make_task(title="Keep my tags", tags=["billing", "urgent"])

    updated = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "in_progress"}
    ).json()

    assert updated["tags"] == ["billing", "urgent"]
    assert updated["status"] == "in_progress"


def test_sending_null_clears_the_tags(client, make_task):
    task = make_task(title="Strip me", tags=["billing"])

    updated = client.patch(f"/api/tasks/{task['id']}", json={"tags": None}).json()

    assert updated["tags"] == []


def test_filter_by_a_single_tag(client, make_task):
    make_task(title="Billing bug", tags=["billing"])
    make_task(title="Shipping bug", tags=["shipping"])

    response = client.get("/api/tasks", params={"tag": "billing"})

    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["Billing bug"]


def test_tag_matching_is_case_insensitive_on_both_sides(client, make_task):
    """Storage lowercases the tag and the filter lowercases the query, so a
    mixed-case tag is found regardless of the case it is queried with. Seeding
    with a mixed-case tag is deliberate: it exercises the storage side too, so
    the test fails if lowercasing is dropped from either end."""
    make_task(title="Billing bug", tags=["Billing"])

    for query in ("BILLING", "billing"):
        titles = [
            task["title"]
            for task in client.get("/api/tasks", params={"tag": query}).json()
        ]
        assert titles == ["Billing bug"], f"query {query!r} did not match"


def test_repeated_tag_params_require_all_tags(client, make_task):
    make_task(title="Both", tags=["billing", "urgent"])
    make_task(title="Only billing", tags=["billing"])

    response = client.get("/api/tasks?tag=billing&tag=urgent")

    assert [task["title"] for task in response.json()] == ["Both"]


def test_unknown_tag_returns_200_with_an_empty_list(client, make_task):
    make_task(title="Billing bug", tags=["billing"])

    response = client.get("/api/tasks", params={"tag": "nonexistent"})

    assert response.status_code == 200
    assert response.json() == []


def test_tag_filter_combines_with_status(client, make_task):
    make_task(title="Open billing", tags=["billing"])
    make_task(title="Closed billing", tags=["billing"], status="done")

    titles = [
        task["title"]
        for task in client.get(
            "/api/tasks", params={"tag": "billing", "status": "todo"}
        ).json()
    ]

    assert titles == ["Open billing"]
