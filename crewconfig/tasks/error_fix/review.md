---
crew: error_fix
key: review
agent: reviewer
label: Technical review
expected_output: "The complete corrected article body in MDX (no front matter, no H1), and nothing else."
context:
  - diagnose
  - write
---

Check the article (the write task's output) against the diagnosis notes, the author's notes in the inputs block and, where needed, the official documentation (fetch_allowlisted_docs).
- The error text is exactly as given, everywhere it appears.
- Every command, subcommand and flag exists in the versions from the context; every fix matches its source.
- Every fix that restarts, deletes or resets something says so before the command.
- Each cause's section works on its own.
- Names, namespaces, versions and paths are the same in every code block and in the prose.
Correct what is wrong and cut what has no source; do not shorten, summarise or restyle otherwise. Return the complete corrected body only: no list of changes, no notes, no comments.
