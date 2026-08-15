# AGENTS.md

Guardrails for AI agents working in this repository. Read this before making changes.

## Stack

- **Backend:** FastAPI + Pydantic v2, running on **Python 3.14**.
- **Storage:** SQLite via the stdlib `sqlite3` module — no ORM, no migration tool.
- **Frontend:** vanilla JS (no build step), served by the same FastAPI app.
- **Tests:** pytest.

## Commands

```bash
# Run locally (serves API + frontend on http://127.0.0.1:8000)
uvicorn app.main:app --reload

# Run the test suite
python -m pytest -q

# Build and run the container (serves on :8000, DB persisted in the /data volume)
docker build -t task-tracker .
docker run -p 8000:8000 task-tracker

# Health checks (both return {"status":"ok"})
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/health
```

`/health` is a plain alias of `/api/health` for the Docker/brief health check; both
are registered before the StaticFiles mount so the static handler cannot shadow them.

## Repository layout

- `app/` — FastAPI application: `main.py` (routes + static mount), `models.py`
  (Pydantic schemas, validation, transition rule), `repository.py` (SQL + derived
  fields), `db.py` (sqlite3 connection + in-place column migration).
- `frontend/` — `index.html`, `styles.css`, `app.js`. No bundler, no dependencies.
- `tests/` — pytest suite, one file per area (`test_tasks`, `test_due_dates`,
  `test_tags`, `test_transitions`, `test_health`), fixtures in `conftest.py`.
- `docs/` — `docs/midcourse/` holds the user stories, mini-ADR, prompt log,
  verification evidence, and reflection.

## Read-first guardrail

**Read `docs/midcourse/mini-adr.md` before changing any behaviour.** The decisions
recorded there were made deliberately and are pinned by tests — changing the code
without reading the rationale will silently break a documented contract.

## Changing app/ and frontend/

`app/` and `frontend/` are changed **only** for a bug fix, a security fix, or a
documented correction. Any such change must be explained in `docs/final-ai-review.md`
(what changed, why, and which decision or test it relates to). Do not refactor,
restyle, or "improve" working code outside of one of those three reasons.

## Project rules (already decided — do not re-litigate)

- **Overdue is derived server-side** in `repository._row_to_dict` and exposed as
  `is_overdue`. Never recompute it in the browser — the `?overdue=` filter and the
  card badge must read the same server value.
- **Status transitions are forward-only and single-step**, enforced in
  `repository.update` via `models.ALLOWED_TRANSITIONS` (`todo → in_progress → done`;
  same-status is a no-op; everything else is a 422). The gate is the repository, not
  the schema, because that is where the current status is known.
- **Tags are normalised at the schema boundary** (`models.normalise_tags`: trim,
  lowercase, de-duplicate, then enforce max 5 × 20 chars) so `POST` and `PATCH` share
  identical behaviour.
- **The frontend derives status options from the backend** (`allowed_transitions` on
  the task response). Do not restate the transition rule in `app.js`.

## Never paste

Do not paste or commit credentials, `.env` values, API tokens, production logs, or
real personal data anywhere in this repo — code, tests, docs, or commit messages.
