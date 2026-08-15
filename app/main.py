"""Task Tracker API.

The frontend is served by this same app from /frontend so that the whole
project runs with one command and no cross-origin configuration.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from app import db, repository
from app.models import (
    InvalidStatusTransition,
    Priority,
    Status,
    Task,
    TaskCreate,
    TaskUpdate,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Task Tracker", version="1.0.0", lifespan=lifespan)


# Health is exposed at two paths from one handler, so the response can never
# differ between them. /api/health keeps this app's "everything under /api"
# convention; /health is a plain alias because the project brief and its Docker
# verification step probe /health specifically. Both are registered before the
# StaticFiles mount at the bottom of this file — otherwise the catch-all static
# handler would shadow /health and return the frontend instead of the JSON.
@app.get("/api/health")
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/tasks", response_model=list[Task])
def list_tasks(
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
    assignee: Optional[str] = Query(default=None, max_length=100),
    overdue: Optional[bool] = Query(
        default=None,
        description="true returns only overdue tasks, false only tasks that are not.",
    ),
    tag: list[str] = Query(
        default=[],
        description="Repeatable. Multiple tags narrow the result to tasks holding all of them.",
    ),
) -> list[dict]:
    return repository.list_tasks(
        status=status,
        priority=priority,
        assignee=assignee,
        overdue=overdue,
        tags=tag,
    )


@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(payload: TaskCreate) -> dict:
    return repository.create(payload)


@app.get("/api/tasks/{task_id}", response_model=Task)
def get_task(task_id: int) -> dict:
    task = repository.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.patch("/api/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, payload: TaskUpdate) -> dict:
    try:
        task = repository.update(task_id, payload)
    except InvalidStatusTransition as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int) -> None:
    if not repository.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")


# Mounted last so that the API routes above take precedence over static files.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
