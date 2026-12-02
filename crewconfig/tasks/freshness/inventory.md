---
crew: freshness
key: inventory
agent: auditor
label: Inventory
expected_output: "A Markdown table: section, exact quote, kind (version, command, flag, API, default, URL, time-sensitive wording, other)."
context: []
---

Read the article named in the inputs block with read_article. When a focus is given, start there, then cover the rest.
List every statement that can go out of date, as a table with the section heading, the exact quote (a command or code line in full) and its kind: version, command, flag, API version or field, default value or limit, URL, time-sensitive wording ("latest", "new", "recently", "now supports"), or other.
Include every code line that names a version, image tag, chart version, apiVersion or flag. Do not judge anything yet. If read_article cannot find the article, answer "ARTICLE_NOT_FOUND:" and what you tried.
