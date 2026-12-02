---
crew: error_fix
key: diagnose
agent: diagnostician
label: Diagnose the error
expected_output: "Notes in Markdown: the exact error and the component that emits it; causes from most to least likely, each with how to confirm it, the fix, how to verify, whether it is disruptive and its source; the author's own case; prevention; related site articles; gaps; source URLs."
context: []
---

Research the error in the inputs block (error, context, notes).
1. fetch_allowlisted_docs: the official documentation, troubleshooting pages and release notes of the software and versions in the context, looking for the exact error text where the documentation has it. A refused fetch means the domain is not allowlisted: list it under gaps.
2. vector_search and read_article: what this site has already published about this error or these components.
Report as short bullets:
- The exact error text and the component that emits it.
- Causes, from most to least likely in the given context. For each: how to confirm it (a command, and what its output means), the fix (exact commands or configuration), how to verify the fix, whether the fix restarts, deletes or resets anything, and the source URL.
- The author's own case: which cause their notes confirm, with their commands and output exactly as given.
- Prevention: the setting, check or alert that would catch it earlier.
- Gaps: what neither the sources nor the notes cover.
- Every source URL you retrieved.
A cause with neither a source nor the author's evidence is listed as "unconfirmed", never presented as fact.
