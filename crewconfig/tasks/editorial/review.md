---
crew: editorial
key: review
agent: reviewer
label: Technical review
expected_output: One JSON object with edits (surgical find/replace patches, or []) and fact_check_flags.
variables: []
contract: "Then the author's notes, and: Do NOT re-emit the whole article body. Return ONE JSON object matching:\n{\"edits\": [{\"find\": \"<exact verbatim substring from the draft to replace>\", \"replace\": \"<corrected text>\", \"reason\": \"<why>\"}], \"fact_check_flags\": [{\"claim\": \"<claim or editor action>\", \"reason\": \"<why>\", \"severity\": \"warning\"|\"error\"}]}.\nLeave `edits` empty (`[]`) when the body needs no text fixes. Reconcile the writer's trailing `NEEDS_FACT_CHECK:` list into `fact_check_flags`: drop items that were verified or fixed, and keep unresolved claims and editor actions."
output_editable: false
---

Check every command, flag and version in the draft against the research sources (fetch_allowlisted_docs only when a needed official page was not already fetched). Statements that come from the author's first-hand notes are the author's own experience: keep them and do not flag them unless they contradict a source. Distinguish a documented default from what the author actually observed; report unresolved discrepancies in fact_check_flags rather than silently rewriting first-hand results. Do not shorten, summarise or restyle the article, and remove any editor note left in the body (a {/* */} or <!-- --> comment, JSX, or TODO line).
