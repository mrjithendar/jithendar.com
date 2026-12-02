---
crew: series
key: plan
agent: planner
label: Plan the series
expected_output: "The series plan in Markdown: title and promise, audience and prerequisites, each part (working title, result, outline, author's material, what needs research or first-hand work, target queries, internal links), dependencies, writing order, and what to leave for later."
context:
  - landscape
---

Plan the series from the landscape notes and the inputs block (topic, audience, notes, parts). Use the number of parts from the inputs when it is given; otherwise choose the number the topic needs and say why.
Write:
- The series title and its promise in one sentence; who it is for and what they need before part one.
- For each part: a working title; the one result the reader has at the end; the outline as H2s; the author's material it uses (from the notes, quoted briefly); what still needs research or first-hand work (a run, a measurement, a screenshot); the target queries from the landscape it answers; and up to three internal links, only paths from the landscape.
- Dependencies: what each part needs from earlier parts. Each part must still make sense to a reader who arrives from search.
- Writing order: which part to write first and why (usually the one with the most material from the author, or the most search demand).
Use fetch_allowlisted_docs only to check that a part's scope matches what the official documentation covers for the current version. A part the notes and sources cannot support goes under "Later, with more material".
