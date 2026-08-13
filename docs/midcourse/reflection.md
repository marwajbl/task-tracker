# Reflection

I used Claude in two roles. In the browser I used it as an advisor: pinning down the
stack, arguing through design decisions, and drafting the code and tests. In Claude
Code I used it as an executor for edits I had already decided on. I kept the
decisions, which two features to build, what the overdue rule should be, where tag
validation belongs, and what to leave out of scope. I also did all the verification
myself: I ran the suite on my machine and worked through the seventeen browser
checks by hand, because nothing in the pytest suite touches the frontend.

Where it helped most was review pressure rather than typing speed. The clearest case
was the tag validator. It read as obviously correct, but when I asked it to trace
`['a','A','a ','b','B',' b']` through the code, it found the five-tag limit was
being enforced before de-duplication, so six values collapsing to two real tags
were rejected with a confusing 422. I would not have found that by reading. The same
kind of question caught a tag filter written as `LIKE '%tag%'`, which matches
substrings: filtering on `billing` would also have returned a `prebilling` tag.

It also cost me time, mostly in ways the tests could not catch. `requirements.txt`
was never written, because it was created in a shell chain whose earlier command had
already failed, so my first install failed outright. A task card was generated as a
`<button>` wrapping an `<h3>`, which is invalid HTML, all forty tests passed,
because the suite is backend-only, and I only found it by reading the markup. Later,
a one-line PowerShell command meant to strip two words from a heading silently
re-encoded every em dash in the file, changing thirty-one lines, and I had to revert
it.

That last one is also where my own review changed the result. The two final checks I
ran,20one for leftover placeholders, one on the diff before committing, each caught
something real: two stale markers still sitting in headings, and a corrupted file
that would otherwise have gone in. Neither was caught by the tests. Running the
check even when the work looked finished is what kept both out of the submission.