# Prompt log

Tool used: Claude (Anthropic), web interface, for planning, implementation and
test authoring. Prompts are reproduced as sent, including the weak ones.

> **Entries marked `[TO COMPLETE]` are mine to fill in after my own review pass.**
> They are the points where I still have a judgement call to make, and the log
> should record what I actually decided rather than what was suggested to me.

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

### F1-P4 — `[TO COMPLETE]` Timezone handling

The implementation compares naive calendar dates against server-local
`date.today()`, and the ADR lists timezone-aware deadlines as out of scope. I need
to decide whether that is acceptable for this project or whether it is a real bug
worth 20 minutes.

*Prompt I sent:*

*What came back:*

*What I decided and why:*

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

### F2-P4 — `[TO COMPLETE]` Tag chips as filter controls

Clicking a tag chip to filter the board was considered and dropped. I need to
decide whether to add it or leave it out, and record the reason either way.

*Prompt I sent:*

*What came back:*

*What I decided and why:*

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

### X-P4 — `[TO COMPLETE]` My own review pass

The gap found in X-P3 is still open: a test whose name promises case-insensitive
matching does not actually exercise it.

*What I changed:*

*Prompt I used, if any:*
