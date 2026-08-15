# Mini ADR — due dates and tags

Status: accepted, implemented on branch `mid-course-project`.

## Context

Two features had to be added end to end with a small blast radius: optional due
dates with an overdue filter, and tags with tag filtering. The existing app is a
FastAPI backend over SQLite with a no-build-step frontend, and the existing
`GET /api/tasks` already supported `status`, `priority` and `assignee` filters.

## Decisions

### 1. Overdue is derived on the server, not stored, and not computed in the browser

`is_overdue` is calculated in `repository._row_to_dict` on every read:

```
is_overdue = due_date is not None and due_date < today and status != "done"
```

Alternatives considered:

- **Store an `is_overdue` column.** Rejected. It goes stale at midnight with
  nothing to invalidate it, which means a scheduled job for a value that costs one
  comparison to derive.
- **Compute it in `app.js`.** Rejected. The `?overdue=` filter needs the identical
  rule, so the rule would exist twice and drift. The badge and the filter now read
  the same field.

The "due soon" state on the chip *is* computed in the browser. That is deliberate
and not a contradiction: it is presentation only and is not filterable, so there is
no second consumer of the rule to disagree with.

### 2. Past due dates are valid input

The overdue filter is only useful if already-late work can be entered. Validation
checks that the value is a real calendar date, nothing more.

### 3. Tags are a JSON array in a TEXT column, filtered in Python

Alternatives considered:

- **Normalised `tags` + `task_tags` tables.** The textbook answer, and what the
  assistant suggested first. Rejected as out of scope: it adds two tables, join
  logic, orphan cleanup and a migration, to support a five-tag list on a board
  that holds tens of tasks. Worth revisiting if tag rename or tag analytics is
  ever asked for.
- **`WHERE tags LIKE '%billing%'`.** Rejected as incorrect: it matches substrings,
  so `billing` would match a hypothetical `prebilling` tag. Correcting it means
  quoting the JSON delimiters into the pattern, which is fragile.
- **SQLite `json_each`.** Workable, but it pushes AND-across-multiple-tags into a
  correlated subquery for no measurable gain at this size.

Chosen: read the filtered rows, then apply `wanted.issubset(task_tags)` in
`repository.list_tasks`. The cost is bounded by the board size and the intent reads
directly.

### 4. Tags are normalised at the schema boundary

Trim, lowercase, de-duplicate, then enforce max 5 tags of max 20 characters — in
that order. Normalising in `models.normalise_tags` means both `POST` and `PATCH`
inherit identical behaviour, and the repository never sees a tag it has to clean.

Lowercasing is a real product decision, not tidiness: to a user `Billing` and
`billing` are one label, and allowing both would split every tag filter silently.

### 5. Columns are added in place rather than by dropping the database

`db.init_db` reads `PRAGMA table_info` and issues `ALTER TABLE ... ADD COLUMN` for
anything in `ADDED_COLUMNS` that is missing. Rejected the simpler "delete
`tasks.db` and restart", because anyone pulling the branch would lose their data
and the failure mode is a confusing `no such column` error rather than a message.
A migration tool such as Alembic was rejected as disproportionate for two columns.

### 6. `PATCH` distinguishes "omitted" from "explicitly null"

`TaskUpdate` uses `model_dump(exclude_unset=True)`, so omitting `tags` leaves them
alone while sending `null` clears them. Without this, moving a card between columns
would wipe its tags and due date — the exact bug `test_tags_survive_an_unrelated_update`
guards.

### 7. Status transitions are forward-only, single-step, and enforced at the update gate

A task may advance `todo → in_progress → done` one step at a time, or stay where it
is. Skipping a step (`todo → done`) and every backwards move are rejected with 422,
naming both the current and the attempted status. Setting a status to its current
value is a no-op. Creating a task in any status is unaffected.

This came from grader feedback, not my own review: the board accepted any change in
any direction, and the baseline from Modules 1–3 requires illogical transitions to
error.

The rule is one mapping, `models.ALLOWED_TRANSITIONS`, enforced in
`repository.update`. The task response carries a derived `allowed_transitions` field
computed from the same mapping, so the frontend shows only reachable statuses
without restating the rule.

Alternatives considered:

- **Validate at the schema boundary,** like every other field rule. Rejected: a
  Pydantic validator sees only the incoming value, never the task's current status,
  so it cannot tell a legal step from an illegal one. The check has to live where
  both statuses are known, which is the update gate in `repository.update`.
- **Enforce in the UI only,** by hiding illegal options. Rejected as the sole guard:
  it is bypassable by any direct API call and would leave the documented contract
  unprotected. The modal still narrows the options, but it derives them from the
  backend rather than owning the rule.

## Consequences

- One rule for overdue, consumed by both the filter and the UI.
- Tag filtering is correct and readable, at the cost of not scaling to large boards.
  Documented above with the trigger for revisiting it.
- No build step and no migration tool were added, so the run instructions are still
  three commands.
- Status transitions are constrained on the server, and the modal derives its
  options from the same rule rather than duplicating it.
- 28 tests for the two features, then 13 more for the transition rule — 53 total.

## Explicitly out of scope

Drag-and-drop between columns, tag rename or merge, tag autocomplete, saved filter
presets, clickable tag chips as a board filter shortcut, recurring due dates,
timezone-aware deadlines (dates are naive calendar dates compared against
server-local `date.today()`), and per-user notification of overdue work.
