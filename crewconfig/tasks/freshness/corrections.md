---
crew: freshness
key: corrections
agent: editor
label: Corrections
expected_output: "Either UP_TO_DATE and one line on what was checked, or per outdated, deprecated or removed statement: the section, the exact current text, the replacement and the source URL; then what could not be verified."
context:
  - inventory
  - verify
---

Write the corrections for the article named in the inputs block (read it again with read_article where you need the surrounding text).
If no row is outdated, deprecated or removed, answer "UP_TO_DATE", then one line with how many statements were checked and how many could not be verified, and stop.
Otherwise, for each outdated, deprecated or removed row, in the article's order:
- Section: the heading.
- Replace: the exact current text (the whole sentence, or the whole code line).
- With: the replacement, in the article's voice and formatting, changing only what the source requires.
- Why: one line, with the source URL and the version it documents.
When a change affects other passages (a renamed flag used in several blocks, a step a breaking change now requires), list each of them.
Then list the statements that could not be verified, with what is missing. Never write a correction without a source.
