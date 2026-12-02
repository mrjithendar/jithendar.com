---
crew: freshness
key: verify
agent: verifier
label: Verify
expected_output: "The inventory table with three more columns: verdict (current, outdated, deprecated, removed, cannot verify), what the source says now, and the source URL with the version it documents."
context:
  - inventory
---

Check each row of the inventory against the current official documentation with fetch_allowlisted_docs: release notes and changelogs for versions, the CLI or API reference for commands, flags and fields, the configuration reference for defaults. Use each project's current stable version and record which version the page documents.
Give each row a verdict: current; outdated (the article's value or command no longer holds for a reader today, or following it installs a version that is out of support); deprecated (still works, being removed); removed (no longer works); or cannot verify (no reachable official source: say why).
A newer release alone does not make a statement outdated: say what no longer holds.
