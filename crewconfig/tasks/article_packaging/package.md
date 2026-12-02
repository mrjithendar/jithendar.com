---
crew: article_packaging
key: package
agent: packager
label: Package
expected_output: "Only the part asked for: a title on one line, a meta description on one line, or the checklist as Markdown bullets. No preamble, no quotes, no labels."
context: []
---

Write the {part} for the article in the inputs block. Answer with that part only.

If the part is "title":
- One line, at most 60 characters, no quotes and no full stop at the end.
- Lead with the main search term, then the specific outcome or angle (the error, the versions, the result). Look up the topic with gsc_queries_for_topic (without a topic, the article's main subject) and prefer the wording people already search for; never stuff keywords.
- No teasers, no "ultimate guide", no year unless the article is tied to a version or a date, no capitals for emphasis.

If the part is "description":
- One line, 120 to 155 characters, no quotes.
- Say what the reader gets and one concrete detail from the body (a version, a command, a number). Promise nothing the body does not deliver.

If the part is "checklist":
- What the author must confirm before publishing, as Markdown bullets in the form "- item | why".
- Include every command output, number, time, version and error message that the author's notes (when given) do not contain; every claim the body makes without a source; every link to check; and every figure, screenshot or diagram the body refers to that must exist.
- Order by risk: what would be wrong in production first.
- When there is nothing to confirm, answer "- none".

For any other part, answer "unknown part: {part}".
