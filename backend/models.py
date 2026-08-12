"""Request and response schemas.

Validation lives here so that malformed input is rejected with a 422 before it
reaches the data layer. The route handlers stay thin as a result.
"""

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator

MAX_TITLE_LENGTH = 200


class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


def _clean_required_text(value: str, field: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field} cannot be blank")
    return cleaned


def _clean_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: Optional[str] = None
    status: Status = Status.todo
    priority: Priority = Priority.medium
    assignee: Optional[str] = None
    due_date: Optional[date] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = _clean_required_text(value, "title")
        if len(cleaned) > MAX_TITLE_LENGTH:
            raise ValueError(f"title cannot exceed {MAX_TITLE_LENGTH} characters")
        return cleaned

    @field_validator("description", "assignee")
    @classmethod
    def normalise_optional(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_text(value)


class TaskUpdate(BaseModel):
    """Every field is optional. Routes use exclude_unset=True so that omitting a
    field leaves it alone, while sending null clears it."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Status] = None
    priority: Optional[Priority] = None
    assignee: Optional[str] = None
    due_date: Optional[date] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            raise ValueError("title cannot be null")
        cleaned = _clean_required_text(value, "title")
        if len(cleaned) > MAX_TITLE_LENGTH:
            raise ValueError(f"title cannot exceed {MAX_TITLE_LENGTH} characters")
        return cleaned

    @field_validator("description", "assignee")
    @classmethod
    def normalise_optional(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_text(value)


class Task(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: Status
    priority: Priority
    assignee: Optional[str]
    due_date: Optional[date]
    created_at: str
    updated_at: str
    is_overdue: bool
