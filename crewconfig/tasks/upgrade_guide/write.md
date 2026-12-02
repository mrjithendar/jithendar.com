---
crew: upgrade_guide
key: write
agent: writer
label: Write the upgrade guide
expected_output: "The complete article body in MDX (no front matter, no H1)."
context:
  - research
---

Write the upgrade guide in MDX from the research notes, following the style guide (style_guide). The inputs block holds the software, the versions, the author's environment and, when given, the author's notes from doing the upgrade: those are first-hand, so write those parts in the first person and keep their commands, output and numbers exactly.
Structure (H2s worded for this upgrade):
- Opening, before the first heading: what changes for an operator moving from from_version to to_version, in two or three sentences.
- Before you upgrade: the breaking changes and removals that need action, each with what to change; the checks to run first (current version, deprecated APIs or settings in use, a backup), with their commands.
- Upgrade path: required intermediate versions and the order of components.
- Steps: one action per step, each with the command or manifest and the output or state to expect before moving on. Keep example names and values the same throughout and say which ones the reader must change.
- Verify: how to prove the whole upgrade worked, end to end.
- Roll back: how to go back, and what cannot be undone.
- Known issues: each with its workaround.
Facts: only from the research notes and the author's notes. Where neither covers a step, say less rather than invent; never fill a version, flag or default from memory. The article never mentions an assistant, a model or that it was drafted for the author.
Links: at most three of this site's articles found with vector_search, only paths the tool returned, where they are the natural next read.
Code: every block declares its language and is complete enough to copy and run.
No editor's notes, TODOs, HTML or MDX comments in the body: the site publishes the body as written.
