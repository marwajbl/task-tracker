# Release Evidence

## Baseline

- Branch: `final-project`
- Date: 15 August 2026
- Local app run command: `uvicorn app.main:app`
- /health result: `HTTP/1.1 200 OK`, `{"status":"ok"}`
  - `GET /api/health` returns the same response; `/health` is a plain alias of it.
- Frontend check: Opened http://127.0.0.1:8000 after the package rename; the Kanban board renders and the create/edit modal opens.
- Test command: `python -m pytest -q`
- Test result: 59 passed, 1 warning
  - Baseline before final work: 53 passed.
  - After adding the `/health` alias: 54 passed.
  - After review fixes: 59 passed, 1 warning.
  - The single warning is a `StarletteDeprecationWarning` raised inside Starlette's own `TestClient` — library code, not this project.

## CI evidence

- Workflow file: `.github/workflows/ci.yml`
- Latest run link or note: run [31904431946](https://github.com/marwajbl/task-tracker/actions/runs/31904431946) is green with 59 passing.
  - Earlier run [31901164010](https://github.com/marwajbl/task-tracker/actions/runs/31901164010) showed `54 passed, 1 warning in 0.75s` on Python 3.14.7.
- Test command used by CI: `python -m pytest -q`
- Shortcut check: no continue-on-error / no `|| true` / pytest is not skipped.
  - The pytest step is unconditional (no `if:`).
  - `python-version` is pinned to `"3.14"`, quoted so YAML does not read it as a float.

## Docker evidence

- Build command: `docker build -t task-tracker .`
- Run command: `docker run -d -p 8080:8000 --name tt task-tracker`
- /health check: `curl http://127.0.0.1:8080/health` -> `HTTP/1.1 200 OK`, `{"status":"ok"}`
  - `docker inspect --format='{{.State.Health.Status}}' tt` -> `healthy` (the Dockerfile `HEALTHCHECK` probes `/health`).
- Non-root check, if implemented: `docker exec tt whoami` -> `appuser`
- No-baked-secrets check: `docker run --rm task-tracker sh -c "ls -a /app"` -> only `app`, `frontend`, `requirements.txt` — no `.env`, database, or secret files baked in.
  - Runtime deps only: `ls /opt/venv/lib/python3.14/site-packages` shows `fastapi`, `pydantic`, `starlette`, `uvicorn` and their deps, and no `pytest` or `httpx`.

## Documentation claim-vs-reality log

| Claim checked | Evidence used | Result | Change made, if any |
| --- | --- | --- | --- |
| README said `uvicorn backend.main:app` | Checked against the repo after the rename | Wrong | Updated to `app.main:app` |
| Brief and Docker check assume `GET /health` | Checked the running app | The app only served `/api/health` | Added a `/health` alias plus a test that both paths return the same body |
| Dockerfile claimed a non-root user | Ran `docker exec tt whoami` | Confirmed `appuser` | None |
| CI showed a green tick | Opened the run log and read the test step | 54 tests genuinely ran, not zero | None |
