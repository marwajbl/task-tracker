# Prompt log

Tool used: Claude (Anthropic), web interface, for planning, implementation and
test authoring. Prompts are reproduced as sent, including the weak ones.

---

## Session opening — a weak prompt, rewritten

### Weak prompt (as actually sent)

> "i have a mid course project for this course in aub and i want you to help me do
> it please in a way that doesnt look ai generated, really professional and
> organized too. guide me through all the steps i need to do to complete it and
> lets finish it"

**What came back:** a process plan rather than code, plus a push back — the
assistant pointed out that "doesn't look AI generated" is the wrong target for a
course whose deliverable is an honest record of AI-assisted work, and that the
prompt log and reflection have to be mine. It also refused to start coding until it
knew the existing repository state and stack.

**Why it is weak:** no stack, no scope, no constraints, no definition of done, and
one instruction ("doesn't look AI generated") that conflicts with the assignment.
It optimises for appearance instead of behaviour.

### Rewritten prompt

> "Build a Task Tracker with FastAPI + Pydantic v2, SQLite via stdlib `sqlite3`,
> and a vanilla-JS Kanban frontend served by the same app — no build step. Two
> stages, committed separately: (1) base CRUD with status/priority/assignee filters
> and a pytest suite; (2) two features on a branch — optional due dates with an
> overdue filter, and tags. Constraints: validation at the schema boundary so bad
> input returns 422; every test uses an isolated tmp_path database; no new
> dependencies beyond fastapi/uvicorn/pytest/httpx. Show me the failing output
> before you fix anything. Don't write my reflection."

**Difference that mattered:** naming the two-stage commit structure produced a real
baseline to verify against. The "show me failing output" constraint is what produced
the Break Test evidence instead of a claim that the tests work.

---

## Feature 1 — Due dates and overdue filter

### F1-P1 — Scoping the overdue rule

> "For the due date feature, define the overdue rule precisely before writing code.
> Where should it be computed — stored column, backend derived field, or frontend?
> Give me the tradeoffs and pick one."

**Returned:** three options with tradeoffs. Recommended a backend-derived field.
Rejected a stored column because it goes stale at midnight with nothing to
invalidate it; rejected browser computation because `?overdue=` needs the same rule
and it would then exist twice.

**Decision:** accepted the backend-derived field. Reasoning recorded in the ADR,
decision 1.

### F1-P2 — Challenging a validation assumption

> "You're validating that due_date must be in the future. Justify that or remove
> it."

**Returned:** conceded it was wrong. If past dates cannot be entered, the overdue
filter can only ever show tasks that aged into lateness while the app was running,
so a user logging already-late work is blocked.

**Accepted:** the removal. **Added on top:**
`test_past_due_date_is_allowed_and_flagged_overdue`, so a future "helpful" fix
cannot reintroduce it silently.

### F1-P3 — Chip design and the second source of truth

> "The card chip has three states: normal, due soon, overdue. Overdue comes from
> the server flag. Where does 'due soon' come from, and doesn't that recreate the
> duplicate-rule problem we just avoided?"

**Returned:** the distinction that overdue is contract-level state driving a
filter, while "due soon" is presentation only and deliberately not filterable, so
there is no second consumer to disagree with.

**Accepted,** on the condition that it is written down — it now sits in a comment
above `buildDueChip` and in ADR decision 1, because it looks like an inconsistency
to anyone reading the code cold.

### F1-P4 — Timezone handling

The implementation compares naive calendar dates against server-local
`date.today()`, and the ADR lists timezone-aware deadlines as out of scope. I need
to decide whether that is acceptable for this project or whether it is a real bug
worth 20 minutes.

*Prompt I sent:*

> "Due dates are naive calendar dates compared against server-local date.today().
> What breaks, and is it worth fixing for this project?"

*What came back:* the one real consequence is that a deadline flips to overdue at
midnight in the *server's* timezone, not the user's. Because both the stored due
date and `date.today()` are naive calendar dates, a task due "today" stays on time
or turns late according to where the server thinks the day boundary is. For a user
in a different zone that boundary can be hours early or late — a task can read
overdue while it is still that day for the user, or the reverse. Nothing else
breaks: the rule is consistent, and the badge and the `?overdue=` filter read the
same server-derived field, so they never disagree with each other — they can only
disagree with the user's wall clock.

*What I decided and why:* accepted as-is. The app runs locally for a single user, so
the server's zone and the user's zone are the same one and the midnight boundary is
correct by construction. It becomes a real bug the moment the app is deployed for
users in more than one timezone, and the fix at that point is to compare the due
date against a date resolved in the user's zone rather than the server's, not to
change how the date is stored.

---

## Feature 2 — Tags

### F2-P1 — Storage shape

> "For tags: compare a JSON array in a TEXT column against a normalised
> tags/task_tags pair for this codebase. Assume a board of tens of tasks and max 5
> tags each. Recommend one and tell me the condition under which the other becomes
> correct."

**Returned:** recommended the JSON column at this scale; named tag rename and tag
analytics as the triggers that would justify normalising later.

**Rejected** the normalised schema as out of scope — two tables, join logic, orphan
cleanup and a migration to hold a five-item list. **Accepted** the JSON column, and
kept the revisit trigger in the ADR so the decision is not silently permanent.

### F2-P2 — Rejecting an incorrect filter implementation

> "You've written `WHERE tags LIKE '%' || ? || '%'` for tag filtering. What does
> that match that it shouldn't?"

**Returned:** acknowledged substring matching — filtering on `billing` would also
match a `prebilling` tag. Offered either quoting the JSON delimiters into the
pattern or `json_each`.

**Rejected both** and moved the matching into Python with
`wanted.issubset(task_tags)`. Pattern-quoting is fragile, and `json_each` pushes
multi-tag AND into a correlated subquery for no measurable gain at this size.
Recorded in ADR decision 3.

### F2-P3 — Ordering of normalisation and limits

> "Submit tags ['a','A','a ','b','B',' b'] against your validator and tell me what
> happens."

**Returned:** traced it and found a real bug — the 5-tag maximum was enforced
before de-duplication, so six values collapsing to two real tags returned a 422
complaining about too many tags.

**Accepted the fix** (normalise first, then enforce the limit) and required a
regression test:
`test_deduplication_happens_before_the_maximum_is_enforced`. This is the entry I
would point at if asked what asking a targeted question is worth — the validator
looked obviously correct on reading.

### F2-P4 — Tag chips as filter controls

Clicking a tag chip to filter the board was considered and dropped. I need to
decide whether to add it or leave it out, and record the reason either way.

*Prompt I sent:*

> "should the tag chips on a task card be clickable to filter the board by that
> tag? Look at frontend/app.js (how cards and tag chips are built) and
> frontend/index.html before answering."

*What came back:* leave it out. The card is already an `<article>` with
`role="button"`, `tabIndex=0` and `click`/`Enter`/`Space` handlers that open the
edit modal, and the tag chips are plain `<li>` items nested inside it. Making a chip
clickable puts an interactive control inside an interactive control — a chip click
would also fire the card's own handler unless that is suppressed, and a nested
widget inside `role="button"` is the ambiguous target keyboard and screen-reader
users struggle with. The `#filter-tags` input above the board already filters by one
tag or several with AND semantics, so the feature would duplicate an existing
control to save typing one word.

*What I decided and why:* left out, because the filter input above the board already
covers the use case and a clickable chip inside a clickable card adds a competing
click behaviour plus more keyboard and screen-reader handling to save typing one
word.

---

## Cross-cutting

### X-P1 — Deprecation warning at baseline

> "The baseline run shows a DeprecationWarning. Fix it or explain why it should
> stay."

**Returned:** `@app.on_event("startup")` is deprecated; replaced it with an
`asynccontextmanager` lifespan handler. Correctly left the remaining warning alone
because it originates inside Starlette's test client, not this project.

**Accepted.** Fixed before branching so feature work started from a clean run.

### X-P2 — Invalid markup found during review

> "The card is a `<button>` containing an `<h3>`. Is that valid HTML?"

**Returned:** no — `<button>` accepts phrasing content only. Rewrote the card as an
`<article>` with `role="button"`, `tabIndex=0` and an explicit `Enter`/`Space`
handler.

**Accepted, with a check attached.** The pytest suite is backend-only and could
never have caught this, so a before/after behaviour contract was recorded manually
instead — see `verification.md` section 5. This is the clearest case in the project
of tests passing while the code was still wrong.

### X-P3 — Forcing the tests to prove themselves

> "Break the overdue comparison to `<=` and the tag lowercasing, run the suite each
> time, show me the actual failure output, then restore and show green."

**Returned:** both breaks, both failure traces, both restorations — reproduced in
`verification.md` section 6. It also surfaced something not asked for:
`test_tag_filter_is_case_insensitive` stayed green through the lowercasing break,
because the filter lowercases the query and that test stores an already-lowercase
tag. So it passes for a reason unrelated to its name.

**Recorded rather than fixed,** as a known gap in the suite.

### X-P4 — My own review pass

The gap found in X-P3 is still open: a test whose name promises case-insensitive
matching does not actually exercise it.

*What I changed:* `test_tag_filter_is_case_insensitive` seeded a task with an
already-lowercase tag (`["billing"]`), so it only exercised the query side of
normalisation and stayed green even with storage-side lowercasing removed. Reseeded
it with a mixed-case tag (`["Billing"]`) and renamed it to
`test_tag_matching_is_case_insensitive_on_both_sides`; it now asserts the task is
found by both an uppercase (`BILLING`) and a lowercase (`billing`) query, so it
covers the storage and query sides together. Committed as `0589a75`.

*Prompt I used:* the X-P3 prompt extended with "create the task with a mixed-case
tag" and "prove it by removing `.lower()` and showing the failure output". With
`.lower()` removed from `normalise_tags` the test failed with
`assert [] == ['Billing bug']` on query 'BILLING'; restoring `.lower()` returned the
suite to 40 passed.

---

## Post-submission — status transitions from grader feedback

### GF-1 — Illogical transitions were accepted

The project came back Unmet. The grader's feedback, verbatim, was the input:

> "Everything works. One issue came up when I ran the board. Task status can move
> freely in any direction: To do → Done, Done → In progress, In progress → To do,
> all accepted without error. According to the baseline built from Modules 1-3 which
> should be the base for this project, those transitions should give errors since
> they are illogical transitions."

**Returned:** a forward-only, single-step rule — `todo → in_progress → done`, one
step at a time, same-status a no-op, everything else rejected with 422 naming both
statuses. Enforced in `repository.update` at the update gate, because that is the
only place both the current and the attempted status are known — a schema validator
sees only the incoming value. The rule is one mapping, `ALLOWED_TRANSITIONS`, and
the task response gained a derived `allowed_transitions` field so the modal shows
only reachable statuses without restating the rule in `app.js`.

**Accepted, with two things changed on top of the suggestion:**

- Two existing tests performed a direct `todo → done`, which is now illegal, so they
  went red. They were rerouted rather than weakened:
  `test_completing_a_task_clears_the_overdue_flag` now walks
  `todo → in_progress → done`, and `test_patch_updates_only_the_supplied_fields`
  moves the single legal step to `in_progress`. Their intent was unchanged; only the
  now-illegal shortcut was.
- The rule was proved the same way as X-P3: disabled with an early `return`, suite
  run to show the failures, then restored — reproduced in `verification.md`, Break
  Test 3.
