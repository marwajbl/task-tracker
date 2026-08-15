# Final AI Review and Ownership Evidence

Branch `final-project`, 15 August 2026. This is the record of AI-suggested changes
reviewed for the final phase — what was accepted, what was rejected, and why.

## AGENTS.md guardrails

- Repo-specific stack and commands included: yes
- Docs-first/read-first guardrail included: yes
- Unexpected app/frontend edits rule included: yes

## AI code review mini-log

| AI comment | Grade: Useful / Noise / Wrong | Reason | Verification or decision |
| --- | --- | --- | --- |
| `requirements.txt` ships `pytest` and `httpx` into the runtime image via the copied venv | Useful | Real, verified in the image | Fixed by splitting `requirements-dev.txt`; re-verified `site-packages` |
| No `HEALTHCHECK` despite `/health` existing for that purpose | Useful | The endpoint was not wired into the container lifecycle | Added; `docker inspect` reports `healthy` |
| `docs/midcourse/verification.md` still says `backend.main:app` and `backend/models.py` after the rename | Wrong | That file is dated evidence of a run that actually happened under `backend/`; rewriting it would falsify a record. I had already reverted this exact edit earlier for the same reason | Rejected, left unchanged |
| CI runs twice for branches with an open PR | Useful | Genuine waste | Noted, not acted on — no PR is open |
| `requirements.txt` has a UTF-8 BOM | Noise | pip strips it, pre-existing, not in the diff | Removed anyway while splitting the file |

## AI security mini-review

| Finding | File evidence | Grade: Valid / False Positive / Noise | Reason | Next action |
| --- | --- | --- | --- | --- |
| No authentication on any endpoint | `app/main.py` routes (unauthenticated `DELETE` at L86–89) | Valid | Unauthenticated `DELETE` is real | Out of scope: the brief forbids adding authentication. Recorded |
| Unpinned dependencies (`>=`) | `requirements.txt` | Valid | Non-reproducible builds | Accepted, noted as a follow-up |
| Test tooling in the runtime image | Dockerfile builder venv (`pip install -r requirements.txt` copied to runtime) | Valid | Confirmed | Fixed |
| Unbounded `description` and `assignee` | `app/models.py` | Valid | Unbounded write with no auth | Fixed, caps added with tests |
| f-string SQL | `app/repository.py`, `app/db.py` | False Positive | The interpolated fragments are module constants (`TASK_COLUMNS`, `ADDED_COLUMNS`) and Pydantic field names, and every value is passed as a `?` parameter. A pattern, not a vulnerability | No change |

## Manual security check

I opened the CI run log and read the test step output rather than trusting the green
tick, confirming 54 tests actually executed. A workflow can be green having run zero
tests.

## One AI output I rejected or corrected

The first Dockerfile built successfully and all 54 tests passed, but the container
exited on startup with `sqlite3.OperationalError: unable to open database file` at
`app/db.py` line 42.

Cause: `WORKDIR /app` is root-owned, the image switches to the non-root `appuser`,
and `db_path()` defaults to the relative path `tasks.db`. The tests never caught it
because `conftest.py` points `TASK_TRACKER_DB` at a writable `tmp_path`, so the suite
never exercises the default path or a non-root filesystem — the failure only appears
inside the container.

Fix, in the Dockerfile: create `/data` owned by `appuser`, set
`TASK_TRACKER_DB=/data/tasks.db`, and declare it a `VOLUME`, all before the `USER`
switch. Re-verified with `docker exec tt whoami` (`appuser`) and
`docker inspect ... .State.Health.Status` (`healthy`).

## Three AI usage rules

1. Never paste: credentials, `.env` values, API tokens, production logs, or real personal data into prompts, code, tests, docs, or commit messages.
2. Always verify: run the command, read the output, or inspect the artifact before claiming success — as done here by reading the CI test step instead of the green tick, running `docker exec tt whoami`, and listing `site-packages` to confirm no test tooling shipped.
3. Record AI contributions by: logging each prompt and outcome (prompt log, mini-ADR, this review and the release evidence) and grading every AI comment — Useful / Noise / Wrong for code review, Valid / False Positive / Noise for security — with the reason and the decision taken.

## Ownership statement

I directed the decisions in this project and verified the results myself. I chose
the features, the overdue rule, the transition rule, and what to leave out of
scope, and I ran every check recorded here, the tests, the browser passes, the
Docker build, and the CI log. Where I disagreed with AI review findings I said so
and why: I rejected the suggestion to rewrite an older evidence file, because it
records a run that genuinely happened under the old package name, and I graded the
f-string SQL finding a false positive after checking the interpolated values are
module constants with every value parameterised. This project also came back Unmet
once, for a rule missing from the base I had rebuilt, and fixing that taught me
more than the parts that went smoothly. I'm comfortable submitting this because I
can explain every file in it, including the ones I'd still change.
