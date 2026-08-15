"""Request and response schemas.

Validation lives here so that malformed input is rejected with a 422 before it
reaches the data layer. The route handlers stay thin as a result.
"""

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, ValidationInfo, field_validator

MAX_TITLE_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 2000
MAX_ASSIGNEE_LENGTH = 100
MAX_TAGS = 5
MAX_TAG_LENGTH = 20

# Length caps for the optional free-text fields, keyed by field name so the two
# validators below can share one code path and produce a field-specific message.
OPTIONAL_TEXT_LIMITS = {
    "description": MAX_DESCRIPTION_LENGTH,
    "assignee": MAX_ASSIGNEE_LENGTH,
}


class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# Forward-only, single-step status flow: a task advances todo → in_progress →
# done, one column at a time. This mapping is the single source of truth for the
# rule — the backend enforces it on every update, and the frontend can be derived
# from it later rather than restating the allowed moves in JavaScript.
ALLOWED_TRANSITIONS: dict[Status, set[Status]] = {
    Status.todo: {Status.in_progress},
    Status.in_progress: {Status.done},
    Status.done: set(),
}


class InvalidStatusTransition(ValueError):
    """Raised when a status change violates the forward-only flow."""


def ensure_valid_transition(current: Status, new: Status) -> None:
    """Allow a step forward or no change; reject skips and backwards moves.

    Setting a status to its current value is a no-op and is permitted. Anything
    else that is not the single legal step forward is rejected with a message
    naming both the current and the attempted status.
    """
    if new != current and new not in ALLOWED_TRANSITIONS[current]:
        raise InvalidStatusTransition(
            f"cannot change task status from {current.value} to {new.value}: "
            "status can only move forward one step at a time"
        )


def _clean_required_text(value: str, field: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field} cannot be blank")
    return cleaned


def normalise_tags(values: Optional[list[str]]) -> list[str]:
    """Trim, lowercase and de-duplicate tags, preserving first-seen order.

    Lowercasing is deliberate: "Urgent" and "urgent" are the same label to a
    user, and letting both exist would silently split every tag filter.
    """
    if values is None:
        return []

    cleaned: list[str] = []
    for raw in values:
        tag = raw.strip().lower()
        if not tag:
            raise ValueError("tags cannot contain blank values")
        if len(tag) > MAX_TAG_LENGTH:
            raise ValueError(f"each tag must be {MAX_TAG_LENGTH} characters or fewer")
        if tag not in cleaned:
            cleaned.append(tag)

    if len(cleaned) > MAX_TAGS:
        raise ValueError(f"a task can have at most {MAX_TAGS} tags")
    return cleaned


def _clean_optional_text(
    value: Optional[str], field: str, max_length: int
) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValueError(f"{field} cannot exceed {max_length} characters")
    return cleaned


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: Optional[str] = None
    status: Status = Status.todo
    priority: Priority = Priority.medium
    assignee: Optional[str] = None
    due_date: Optional[date] = None
    tags: list[str] = []

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return normalise_tags(value)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = _clean_required_text(value, "title")
        if len(cleaned) > MAX_TITLE_LENGTH:
            raise ValueError(f"title cannot exceed {MAX_TITLE_LENGTH} characters")
        return cleaned

    @field_validator("description", "assignee")
    @classmethod
    def normalise_optional(cls, value: Optional[str], info: ValidationInfo) -> Optional[str]:
        return _clean_optional_text(value, info.field_name, OPTIONAL_TEXT_LIMITS[info.field_name])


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
    tags: Optional[list[str]] = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: Optional[list[str]]) -> list[str]:
        # An explicit null clears every tag; omitting the field leaves them alone.
        return normalise_tags(value)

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
    def normalise_optional(cls, value: Optional[str], info: ValidationInfo) -> Optional[str]:
        return _clean_optional_text(value, info.field_name, OPTIONAL_TEXT_LIMITS[info.field_name])


class Task(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: Status
    priority: Priority
    assignee: Optional[str]
    due_date: Optional[date]
    tags: list[str]
    created_at: str
    updated_at: str
    is_overdue: bool
    allowed_transitions: list[Status]
