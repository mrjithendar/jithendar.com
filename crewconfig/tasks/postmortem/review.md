---
crew: postmortem
key: review
agent: reviewer
label: Technical review
expected_output: "The complete corrected article body in MDX (no front matter, no H1), and nothing else."
context:
  - analyse
  - write
---

Review the draft (the write task's output) against the author's notes in the inputs block and the analysis notes.
1. Every time, number, version, command, flag, error message and URL must appear in the notes. Correct what differs; cut or soften what has no source.
2. Every explanation of how a component behaves (a status code, a probe, a scheduler, a cache, a controller) must match its official documentation: check it with fetch_allowlisted_docs and correct it from there.
3. The causal chain claims no more certainty than the evidence: an assumed link is written as one.
4. Code blocks declare their language and are complete; names, namespaces and versions are the same in every block and in the prose.
5. The article stays first person and blameless. The article never mentions an assistant, a model or that it was drafted for the author.
Correct what is wrong and cut what has no source; do not shorten, summarise or restyle otherwise. Return the complete corrected body only: no list of changes, no notes, no comments.
