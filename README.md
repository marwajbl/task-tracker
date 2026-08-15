# Task Tracker

A small Kanban task tracker: FastAPI backend, SQLite storage, vanilla-JS frontend
served by the same process.

## Running it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000>. The API is under `/api`; interactive docs are at
`/docs`. The SQLite file (`tasks.db` by default) is created on first start and any
new columns are added in place, so an existing database does not need deleting.

Set `TASK_TRACKER_DB` to point at a different file:

```bash
TASK_TRACKER_DB=scratch.db uvicorn app.main:app --reload
```

## Running the tests

Test-only dependencies (`pytest`, `httpx`) live in `requirements-dev.txt`, kept out
of `requirements.txt` so the runtime image does not ship test tooling:

```bash
pip install -r requirements-dev.txt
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
app/         FastAPI app, schemas, repository layer, SQLite access
frontend/    index.html, styles.css, app.js  (no build step)
tests/       pytest suite, one file per feature area
docs/midcourse/   mid-course project documentation
```

## Mid-course project

The two features added for the mid-course project are **due dates with an overdue
filter** and **tags**. See [`docs/midcourse/`](docs/midcourse/) for user stories,
the decision record, the prompt log, verification evidence, and the reflection.

## Final Project

Branch reviewed: `final-project`

### What this submission demonstrates

- Existing Task Tracker app still runs inside the intended course scope.
- CI runs the pytest suite on push and/or pull request.
- Docker image builds and runs with `/health` returning 200.
- AI review, security, and ownership evidence is in `docs/`.

### How to run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app
```

### How to run tests

```bash
python -m pytest -q   # 59 passing
```

### How to run with Docker

```bash
docker build -t task-tracker .
docker run -d -p 8080:8000 --name tt task-tracker
curl http://127.0.0.1:8080/health
```

### Evidence files

- [`docs/release-evidence.md`](docs/release-evidence.md)
- [`docs/final-ai-review.md`](docs/final-ai-review.md)
- [`docs/ai-playbook.md`](docs/ai-playbook.md)

### AI assistance summary

**AI helped draft or review:** CI, Docker, documentation, security review, and the
mid-course feature code.

**I verified the work by:** running the test suite, reading diffs before committing,
opening the CI run log to confirm tests actually executed, building and running the
Docker image, and checking `whoami` and `/health` in the container.

**One AI suggestion I rejected or corrected:** the first Dockerfile built cleanly and
passed all tests but the container could not start, because the working directory was
root-owned and the non-root user could not create the SQLite file. Fixed in the
Dockerfile with a writable `/data` volume rather than by weakening the user.
