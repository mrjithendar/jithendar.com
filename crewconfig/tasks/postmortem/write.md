---
crew: postmortem
key: write
agent: writer
label: Write the postmortem
expected_output: "The complete article body in MDX (no front matter, no H1)."
context:
  - analyse
---

Write the postmortem article in MDX from the analysis notes, following the style guide (style_guide). The inputs block holds the author's original notes: where the analysis and the notes differ, the notes win.
Voice: first person ("I"), as the author who runs the system; blameless and specific. The article never mentions an assistant, a model or that it was drafted for the author.
Structure (H2s worded for this incident):
- Opening, before the first heading: the symptom and its impact in two or three sentences, then one sentence on the cause. No generic introduction.
- What happened: the timeline as a table, then a short narrative of the moments that mattered.
- Why it happened: the causal chain in prose, from trigger to symptom, saying plainly which links are assumed rather than shown. Where three or more components interact, add a mermaid diagram.
- How I fixed it: the exact commands and configuration from the notes, each with the output or result that showed it worked.
- What I changed so it does not happen again: the follow-ups, including what is still open.
- What I would check first next time: a short diagnostic checklist a reader can run against their own system.
Facts: every time, number, command, version, error message and URL comes from the notes. Where the notes have nothing, write less; never invent. Error messages and log lines stay exactly as given, in code blocks.
Links: at most three of this site's articles found with vector_search, only paths the tool returned, where they are the natural next read.
Code: every block declares its language and is complete enough to copy and run.
Length: as long as the incident needs; most land between 1,200 and 2,500 words.
No editor's notes, TODOs, HTML or MDX comments in the body: the site publishes the body as written.
