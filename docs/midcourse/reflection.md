# Reflection

> **This file is mine to write — 250–500 words, in my own words.** The scaffold
> below is prompts to answer, not text to submit. Delete every prompt line before
> submitting, including this one.

---

**Which AI tools I used, and for what specifically.**

Name the tool and split the work honestly: where did it draft, where did it only
advise, and what did I write or decide myself? Concrete beats general — "generated
the repository layer and the first pass of both test suites" says more than
"helped with coding."

*(~60 words)*

---

**One moment AI clearly helped.**

The strongest candidate is F2-P3 in the prompt log: the 5-tag limit was being
enforced before de-duplication, so six values collapsing to two real tags returned
a 422. Worth saying why that mattered — the validator read as obviously correct,
and it was a targeted question rather than a general "check this" that surfaced it.
Use a different moment if one landed harder for me.

*(~100 words)*

---

**One moment AI slowed me down.**

Answer from what actually happened, not from a template failure. Candidates:

- The opening prompt was vague enough that the first exchange produced process
  advice instead of progress, and the stack had to be pinned before anything could
  be built.
- The `<button>` wrapping an `<h3>` shipped and passed all 40 tests, because the
  suite is backend-only. It took a manual read to find, and then a hand-written
  before/after contract to verify the fix — work that existed only because of a
  mistake in generated code.
- The first tag filter used `LIKE '%tag%'`, which would have matched substrings of
  other tags. It looked right and would have shipped a real bug.

*(~100 words)*

---

**One place where my review changed the result.**

This must be something *I* caught or decided, not something the assistant caught
when asked. Look at the `[TO COMPLETE]` entries in the prompt log — the timezone
question, the tag-chips-as-filters call, and the
`test_tag_filter_is_case_insensitive` gap are all still open, and whichever I
resolve is the honest answer here.

*(~100 words)*

---

**Worth a sentence somewhere:** the base tracker was rebuilt from scratch at the
start of this project rather than carried over from Modules 1–3, which is why the
whole history is same-day. Saying so plainly costs nothing and is better than
leaving a reader to wonder at the commit timestamps.
