# Task Tracker

A small Kanban task tracker: FastAPI backend, SQLite storage, vanilla-JS frontend
served by the same process.

## Running it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Then open <http://127.0.0.1:8000>. The API is under `/api`; interactive docs are at
`/docs`. The SQLite file (`tasks.db` by default) is created on first start and any
new columns are added in place, so an existing database does not need deleting.

Set `TASK_TRACKER_DB` to point at a different file:

```bash
TASK_TRACKER_DB=scratch.db uvicorn backend.main:app --reload
```

## Running the tests

```bash
python -m pytest -q
```

Each test runs against its own throwaway SQLite file in a pytest `tmp_path`, so
the suite is order-independent and never touches your development database.

## API

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/api/tasks` | Filters: `status`, `priority`, `assignee`, `overdue`, `tag` (repeatable) |
| `POST` | `/api/tasks` | 201 on success, 422 on validation failure |
| `GET` | `/api/tasks/{id}` | 404 if absent |
| `PATCH` | `/api/tasks/{id}` | Partial update; omitted fields are left alone |
| `DELETE` | `/api/tasks/{id}` | 204 on success, 404 if absent |

`GET /api/tasks?overdue=true&tag=billing&tag=urgent` returns overdue tasks
carrying both tags. Repeated `tag` parameters narrow with AND.

Each task response carries a derived `is_overdue` boolean. It is computed on the
server so the `overdue` filter and the badge in the UI cannot disagree.

## Repository layout

```
backend/     FastAPI app, schemas, repository layer, SQLite access
frontend/    index.html, styles.css, app.js  (no build step)
tests/       pytest suite, one file per feature area
docs/midcourse/   mid-course project documentation
```

## Mid-course project

The two features added for the mid-course project are **due dates with an overdue
filter** and **tags**. See [`docs/midcourse/`](docs/midcourse/) for user stories,
the decision record, the prompt log, verification evidence, and the reflection.
