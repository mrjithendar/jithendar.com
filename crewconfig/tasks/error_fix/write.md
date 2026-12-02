---
crew: error_fix
key: write
agent: writer
label: Write the article
expected_output: "The complete article body in MDX (no front matter, no H1)."
context:
  - diagnose
---

Write the troubleshooting article in MDX from the diagnosis notes, following the style guide (style_guide). The inputs block holds the error, its context and the author's notes: their case is first-hand, so tell it in the first person and keep their commands and output exactly.
Structure:
- Opening, before the first heading: the exact error in a code block, where it shows up, and the most likely cause in one or two sentences.
- Find your cause: the diagnostic commands in order, and what each output points to.
- One H2 per cause, from most to least likely, each self-contained for a reader who jumps straight to it: how to confirm it, the fix, how to verify the fix, and a warning before any command that restarts, deletes or resets something. Put the exact error text in a heading where it reads naturally, as people paste it into search.
- Prevention: the setting, check or alert that would have caught it.
Causes the notes mark "unconfirmed" are left out, or named plainly as unconfirmed.
Facts: only from the diagnosis notes and the author's notes; where neither covers something, say less rather than invent. Error text and log lines stay exactly as given, in code blocks. The article never mentions an assistant, a model or that it was drafted for the author.
Links: at most three of this site's articles found with vector_search, only paths the tool returned, where they are the natural next read.
Code: every block declares its language and is complete enough to copy and run.
No editor's notes, TODOs, HTML or MDX comments in the body: the site publishes the body as written.
