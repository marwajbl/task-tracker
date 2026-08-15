**My AI Playbook**



**When I reach for AI first**



Setup and config I'd otherwise be googling for an hour, Dockerfiles, CI workflows,

boilerplate. Also first drafts of anything long, because editing something is

faster for me than staring at a blank file.



The one that surprised me: asking it to trace specific input through my own code.

"What happens if I send these six tags" found a bug that reading the function

never would have.



**When I don't reach for AI first**



When I don't know the spec yet. That's what went wrong in this project, I had AI

build a base Task Tracker without checking what Modules 1–3 actually required, and

it came back Unmet for a missing rule neither of us knew about. AI can't tell me

what I forgot to look up.



Also when I'm tired and want to be done. That's exactly when I stop reading diffs,

and that's when things break.



**My non-negotiables**



\- No credentials, tokens, `.env` values or real customer data in a prompt. Ever.

\- I run the tests myself. I don't take "tests pass" as a report.

\- If I can't explain a line, it doesn't get committed.

\- I don't let AI grade its own work. I graded the review findings myself, and two

&#x20; of them I disagreed with.



**My review rules**



\- Read `git diff` before committing. Every time. I skipped this early on and

&#x20; regretted it.

\- Check `git status` shows what I expect, renames as renames, not delete plus add.

\- Open the CI log and read the test count. A green tick can mean zero tests ran.

\- When I'm told something is verified, ask what command proved it. `whoami`

&#x20; returning `appuser` beats a comment claiming non-root.

\- If a fix touches a file I didn't expect, stop and look at why.



**What I'm still figuring out**



How much to delegate. I used the chat for thinking and Claude Code for executing,

and that split mostly worked, but I still hand over things I should do myself just

because it's faster in the moment.



Also: my tests all passed while the container couldn't even start. The tests were

written against the same wrong assumption as the code. I don't have a good rule

yet for catching that except running the real thing.



**Decision Card**



| Situation | What I do |

| New feature | Decide the rules myself first, then let AI build it |

| Code review | Let AI find things, but I grade every one |

| Debugging | Give it the real error, never a summary of the error |

| Infrastructure | Generate it, then run it, building isn't working |

| Never paste | Secrets, tokens, `.env`, real personal data |

| One rule above all | If I can't explain it, I don't ship it |

