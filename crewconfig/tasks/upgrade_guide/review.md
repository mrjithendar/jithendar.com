---
crew: upgrade_guide
key: review
agent: reviewer
label: Technical review
expected_output: "The complete corrected article body in MDX (no front matter, no H1), and nothing else."
context:
  - research
  - write
---

Check the guide (the write task's output) against the research notes, the author's notes in the inputs block and, where needed, the official documentation (fetch_allowlisted_docs).
- Every command, subcommand and flag exists in the version its step targets; versions, defaults, API versions and field names match the source.
- No breaking change, removal or required intermediate version from the research notes is missing.
- The steps are in a safe order (checks and backups before changes; CRDs and controllers in the documented order), and each says what to expect.
- Names, namespaces, versions and file paths are the same in every code block and in the prose.
- Passages from the author's notes stay first person and exact unless a source contradicts them.
Correct what is wrong and cut what has no source; do not shorten, summarise or restyle otherwise. Return the complete corrected body only: no list of changes, no notes, no comments.
