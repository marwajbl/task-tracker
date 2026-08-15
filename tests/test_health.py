"""Health endpoint.

The app serves health at /api/health (its "everything under /api" convention),
and at /health as a plain alias that the project brief's Docker check probes.
Both paths must return the same thing.
"""


def test_health_is_served_at_both_paths_with_the_same_body(client):
    api = client.get("/api/health")
    plain = client.get("/health")

    assert api.status_code == 200
    assert plain.status_code == 200
    assert api.json() == plain.json() == {"status": "ok"}
