# Verification

All output below is copied from real runs, not reconstructed.

## 1. Baseline, before any feature work

Taken on `main` before branching, to have a known-good starting point.

```
$ python -m pytest -q
12 passed, 1 warning in 0.10s
```

The single warning is raised inside Starlette's own test client
(`StarletteDeprecationWarning: Using httpx with starlette.testclient is
deprecated`). It comes from library code, not from this project, so it was left
alone rather than silenced.

One warning *was* fixed at baseline: the app used the deprecated
`@app.on_event("startup")` hook. It was replaced with an `asynccontextmanager`
lifespan handler before the branch was cut, so feature work started from a clean
run.

## 2. Backend test results after each feature

| Stage | Command | Result |
| --- | --- | --- |
| Baseline (`main`) | `python -m pytest -q` | 12 passed |
| Feature 1 — due dates | `python -m pytest -q` | 25 passed |
| Feature 2 — tags | `python -m pytest -q` | 40 passed |
| Transition rule — forward-only status (grader feedback) | `python -m pytest -q` | 53 passed |

Final run:

```
$ python -m pytest -q
53 passed, 1 warning in 3.68s
```

28 tests were added for the two features against a required minimum of 4: 13 in
`tests/test_due_dates.py` and 15 in `tests/test_tags.py`. A later round, after the
project came back for the status-transition rule, added 13 more in
`tests/test_transitions.py` — every allowed pair, every rejected pair, the
same-status no-op, and that a rejected move leaves the task unchanged on re-fetch —
bringing the suite to 53.

## 3. Behaviour contract against a live server

Run against `uvicorn backend.main:app --port 8099` with a throwaway database, to
check the real HTTP surface rather than only the in-process test client.

```
=== health ===
{"status":"ok"}

=== frontend served ===
GET / -> 200

=== create, with a past due date and messy tags ===
POST /api/tasks
  {"title":"Chase DataWeld invoice","due_date":"2026-08-01",
   "tags":["  Billing ","billing","URGENT"],"priority":"high"}
->
{
    "id": 1,
    "title": "Chase DataWeld invoice",
    "status": "todo",
    "priority": "high",
    "due_date": "2026-08-01",
    "tags": ["billing", "urgent"],
    "is_overdue": true
}

=== GET /api/tasks?overdue=true ===
['Chase DataWeld invoice']          # 'Prep sprint demo' (due 2026-08-20) excluded

=== GET /api/tasks?tag=billing&tag=urgent ===
['Chase DataWeld invoice']          # AND semantics confirmed

=== rejections ===
422  <- {"title":"  "}                                    blank title
422  <- {"title":"x","due_date":"16-08-2026"}             wrong date format
422  <- {"title":"x","tags":["  "]}                       blank tag
422  <- {"title":"x","tags":["a","b","c","d","e","f"]}    six distinct tags

=== GET /api/tasks?overdue=maybe ===
422
```

Three tags normalised down to two on the way in, and the past due date was
accepted and flagged overdue — the two decisions from the ADR, confirmed over the
wire.

## 4. Manual browser checks

Run at <http://127.0.0.1:8000> on 13 August 2026, Microsoft Edge on Windows 11,
Python 3.14.4. Board seeded by hand with six tasks: one with no deadline, one due
today, one due tomorrow, one due in two weeks, and two already overdue — one of
which was created with the tags `Billing, billing, URGENT` to check normalisation
through the UI rather than only through pytest.

| Check | Expected | Result |
| --- | --- | --- |
| Create a task with no due date and no tags | Card appears in To do, no chips | Pass |
| Create a task due yesterday | Filled red `Overdue since yesterday` chip | Pass |
| Create a task due tomorrow | Outlined `Due tomorrow` chip | Pass |
| Create a task due in two weeks | Plain grey chip with the date | Pass |
| Move an overdue task to Done | Chip loses its red treatment | Pass |
| Deadline filter → Overdue only | Only overdue cards remain, all three columns still rendered | Pass |
| Deadline filter → Hide overdue | Overdue cards disappear, undated tasks stay | Pass |
| Tag filter `billing` | Only billing-tagged cards | Pass |
| Tag filter `billing, urgent` | Only cards holding both | Pass |
| Tag filter with a tag nobody uses | Empty columns with "Nothing here yet.", no error | Pass |
| Submit an empty title | Modal shows `title: Value error, title cannot be blank` | Pass |
| Submit 6 distinct tags | Modal shows the max-tags message, task not created | Pass |
| Clear filters | All tasks return, every control resets | Pass |
| Reload the page | Tasks persist | Pass |
| Escape key / click the backdrop | Modal closes without saving | Pass |
| Tab to a card and press Enter | Edit modal opens | Pass |
| Narrow the window below 780px | Columns stack, controls go full width | Pass |

## 5. Behaviour contract before and after refactor

The refactor was in `frontend/app.js`: the task card was being built as a
`<button>` wrapping an `<h3>`. Browsers accept it, but `<button>` may only contain
phrasing content, so the markup was invalid and the tag list could not be nested
inside it either. The card became an `<article>` with `role="button"`,
`tabIndex=0` and an explicit `Enter`/`Space` handler.

| Behaviour | Before | After |
| --- | --- | --- |
| `python -m pytest -q` | 40 passed | 40 passed |
| Click a card → edit modal opens | Yes | Yes |
| Tab to a card, press Enter → modal opens | Yes | Yes |
| Tab to a card, press Space → modal opens | Yes | Yes |
| Focus ring visible on the card | Yes | Yes |
| Card announces itself to assistive tech | "Edit {title}", button role | Unchanged |
| Tag list renders inside the card | Invalid nesting | Valid |

The pytest suite is backend-only, so it could not have caught this. It was found by
review, and the contract above is what was checked manually instead.

## 6. Break Tests

Two tests were verified by deliberately breaking the code they cover, confirming
the failure, then restoring.

### Break Test 1 — the overdue boundary

Change: in `repository`, `due_date < today` became `due_date <= today` in both the
derived flag and the SQL filter, i.e. the classic off-by-one where "due today"
counts as late.

```
$ python -m pytest -q
FAILED tests/test_due_dates.py::test_a_task_due_today_is_not_yet_overdue - as...
1 failed, 39 passed, 1 warning in 0.43s

    def test_a_task_due_today_is_not_yet_overdue(client, make_task):
>       assert make_task(title="Due today", due_date=TODAY)["is_overdue"] is False
E       assert True is False
```

Restored:

```
$ python -m pytest -q
40 passed, 1 warning in 0.39s
```

The boundary test is doing real work. Note that the other twelve due-date tests
stayed green, which is why the boundary needed its own case — dates chosen a day
either side of today would not have caught this.

### Break Test 2 — tag normalisation

Change: `normalise_tags` had `.lower()` removed, so tags keep their original case.

```
$ python -m pytest -q
FAILED tests/test_tags.py::test_tags_are_trimmed_lowercased_and_deduplicated
FAILED tests/test_tags.py::test_deduplication_happens_before_the_maximum_is_enforced
2 failed, 38 passed, 1 warning in 0.42s

E       AssertionError: assert ['Billing', '...ng', 'URGENT'] == ['billing', 'urgent']
E         At index 0 diff: 'Billing' != 'billing'
E         Left contains one more item: 'URGENT'
```

Two tests caught it, and the second one is the informative failure: without
lowercasing, de-duplication stops collapsing case variants, so the count of
"distinct" tags silently inflates. That is the bug that would have reached the
5-tag limit check and produced a confusing 422 for a user who typed two tags.

Restored:

```
$ python -m pytest -q
40 passed, 1 warning in 0.47s
```

`test_tag_filter_is_case_insensitive` stayed green through this break, because the
filter lowercases the incoming query and that test stores an already-lowercase
tag. Worth recording as a gap: it passes for a reason unrelated to what its name
claims to protect.

### Break Test 3 — the forward-only transition rule

Added after the project came back Unmet on status transitions. Change: the guard
`ensure_valid_transition` in `backend/models.py` was made a no-op with an early
`return`, so every status change is accepted — exactly the behaviour the grader
reported.

```
$ python -m pytest -q tests/test_transitions.py
..FFFFFFFF...

    def test_rejected_transitions_return_422_naming_both_statuses(
        client, make_task, current, new
    ):
        task = make_task(title="Hold still", status=current)
        response = client.patch(f"/api/tasks/{task['id']}", json={"status": new})
>       assert response.status_code == 422
E       assert 200 == 422

    def test_rejected_transition_leaves_the_task_unchanged(
        client, make_task, current, new
    ):
        ...
>       assert refetched["status"] == current
E       AssertionError: assert 'todo' == 'done'

8 failed, 5 passed, 1 warning in 1.18s
```

The eight failures are the four rejected transitions returning 200 instead of 422,
and the four re-fetch checks finding the illegal move applied (here `done → todo`
stuck). The two allowed moves and the three same-status no-ops stayed green, which is
what pins the rule to the rejection tests rather than to some incidental behaviour.

Restored:

```
$ python -m pytest -q
53 passed, 1 warning in 3.43s
```
