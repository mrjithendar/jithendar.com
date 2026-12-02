---
crew: upgrade_guide
key: research
agent: researcher
label: Research the upgrade
expected_output: "Research notes in Markdown: versions covered, breaking changes, deprecations and removals, upgrade path, migration steps with exact commands, changed defaults, known issues, rollback, related site articles, gaps, source URLs."
context: []
---

Research the upgrade of the software in the inputs block from from_version to to_version, for the environment described there when it is given.
1. fetch_allowlisted_docs: the official release notes or changelog of every release between the two versions (every minor release, and patch releases that mention breaking changes or security fixes), and the official upgrade or migration guide. Open the specific pages, not only the landing page. A refused fetch means the domain is not allowlisted: list it under gaps.
2. vector_search and read_article: what this site has already published about the software, to link to and to stay consistent with how the author runs it.
Report as short bullets:
- The versions covered, and the version each page you used documents.
- Breaking changes, removals and deprecations, each with what the operator must change before or during the upgrade.
- The supported upgrade path: required intermediate versions, skipped-version rules, and the order of components (CRDs, controllers, agents, clients).
- Migration steps with the exact commands and manifests as written in the source, and the output or state that shows each worked.
- Changed defaults and new required settings.
- Known issues and their workarounds.
- How to roll back, if the documentation says.
- Gaps: what the official sources do not cover.
- Every source URL you retrieved.
Keep the notes compact: they are for the writer, not a copy of the documentation. Never add a change the sources do not state.
