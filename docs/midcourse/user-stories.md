# User stories

Two features were selected: **due dates with an overdue filter** and **tags**.
Both are visible and usable in the Kanban UI.

---

## Feature 1 — Due dates and overdue filter

### DD-1 Set a due date when creating a task

As a team member, I want to give a task a due date so I know when it needs to be
finished.

Acceptance criteria
- The task modal has a date field, and it is optional.
- Saving with a date stores it and shows it on the card.
- Saving without a date works and the card shows no deadline.
- A malformed date (`16-08-2026`) is rejected with a 422 and the modal shows why.

### DD-2 See at a glance which tasks are late

As a team member, I want overdue tasks to stand out so I can triage without
opening every card.

Acceptance criteria
- A task with a due date before today and a status other than `done` is overdue.
- Overdue cards show a filled red deadline chip; other cards show a plain chip.
- A task due today is not yet overdue.
- Moving an overdue task to `done` removes the overdue treatment.

### DD-3 Filter the board down to overdue work

As a team lead, I want to view only overdue tasks so I can run a standup from the
board.

Acceptance criteria
- `GET /api/tasks?overdue=true` returns only overdue tasks.
- `overdue=false` returns everything else, including tasks with no due date.
- The deadline dropdown drives this filter and combines with priority and assignee.
- A non-boolean value returns 422.

### DD-4 Change or remove a deadline

As a team member, I want to move or drop a deadline when plans change.

Acceptance criteria
- Editing the date field and saving updates the due date.
- Clearing the field removes the due date, and the card stops showing a chip.
- The overdue treatment recalculates immediately after the change.

### AI assumption corrected — Feature 1

The first design the assistant proposed **rejected due dates in the past** as
invalid input. That is wrong for this product: you frequently log work that is
already late, and if past dates cannot be entered, the overdue filter can only
ever show tasks that aged into lateness while the app was running. Past dates are
accepted deliberately, and `test_past_due_date_is_allowed_and_flagged_overdue`
pins that behaviour so it cannot be "fixed" back.

A second assumption was that overdue could be computed in the browser, since the
frontend already has the date. Rejected: the `?overdue=` filter needs the same
rule, and two implementations of one rule drift. The rule lives in
`repository._row_to_dict` and the UI only reads the flag.

---

## Feature 2 — Tags

### TG-1 Tag a task

As a team member, I want to label a task so related work can be grouped.

Acceptance criteria
- The modal accepts comma-separated tags.
- Tags render as chips on the card.
- A task with no tags is valid and shows no chips.

### TG-2 Tags are stored in one predictable form

As a team member, I want `Billing`, `billing` and ` billing ` to be the same tag
so filters do not silently split.

Acceptance criteria
- Tags are trimmed and lowercased before storage.
- Duplicates within one request collapse to a single tag, first-seen order kept.
- A blank or whitespace-only tag is rejected with 422.
- A tag longer than 20 characters is rejected with 422.
- More than 5 distinct tags on one task is rejected with 422.

### TG-3 Filter the board by tag

As a team member, I want to see only tasks carrying a tag.

Acceptance criteria
- `GET /api/tasks?tag=billing` returns only tasks with that tag.
- Matching is case-insensitive.
- Repeated `tag` parameters require *all* the named tags.
- A tag nobody uses returns 200 with `[]`, and the columns stay visible.
- Tag filtering combines with status, priority, assignee and overdue.

### TG-4 Editing a task does not lose its tags

As a team member, I want to drag a task across the board without its labels
disappearing.

Acceptance criteria
- A PATCH that omits `tags` leaves existing tags untouched.
- A PATCH sending `tags: []` or `tags: null` clears them.
- Replacing tags through the modal saves the new set.

### AI assumption corrected — Feature 2

The assistant's first cut enforced the 5-tag maximum **before** de-duplicating,
so submitting `["a", "A", "a ", "b", "B", " b"]` — six values that collapse to two
real tags — returned a 422 complaining about too many tags. Order was inverted so
normalisation runs first and the limit applies to the final set.
`test_deduplication_happens_before_the_maximum_is_enforced` covers it.

The assistant also proposed a normalised `tags` + `task_tags` join table. Rejected
as out of scope for this sprint; see the ADR.

---

## Status transitions — forward-only

This rule was not in my original build. It came from **grader feedback**, not my
own review: the board accepted any status change in any direction, and the baseline
from Modules 1–3 requires illogical transitions to error. It is recorded here
because the correction is now part of the feature set.

### ST-1 A task advances one step at a time

As a team lead, I want a task to move forward through the board in order, so the
board reflects a real workflow rather than arbitrary jumps.

Acceptance criteria
- `todo → in_progress` is allowed.
- `in_progress → done` is allowed.
- `todo → done` is rejected with 422 — it skips a step.
- Any backwards move (`in_progress → todo`, `done → in_progress`, `done → todo`) is
  rejected with 422.
- The 422 message names both the current and the attempted status.
- Setting a status to its current value is a no-op: 200, and the task is unchanged.
- Creating a task in any status is still allowed; only transitions are constrained.
- The edit modal offers only the current status and its one legal next step, and
  those options are derived from the backend rule, not restated in the frontend.
