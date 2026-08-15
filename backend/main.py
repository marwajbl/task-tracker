"""Task Tracker API.

The frontend is served by this same app from /frontend so that the whole
project runs with one command and no cross-origin configuration.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from backend import db, repository
from backend.models import (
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


@app.get("/api/health")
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
