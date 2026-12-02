# CrewAI configuration

The CrewAI setup of jithendar.com as files: every crew with its agents and tasks, every flow, skill, schedule and
content source, and, read-only, the tools and prompt guardrails they run with. This folder is the source the site's
configuration is restored from after a deployment, and every change to it is a reviewed commit.

Written by the CMS (AI & SEO → Configuration → Export, or Write to repository). Edit the files here or in the admin's
repository editor; the CMS rewrites `manifest.json`, this README and `schemas/` on its next write.

| File | What | Items | On import |
|---|---|---|---|
| `crews/<key>.yaml` | Crews, each with its agents and tasks | 2 crews, 4 agents, 4 tasks | imported |
| `flows/<key>.yaml` | Flows defined here (step flows, content flows) | 1 | imported |
| `builtin-flows.yaml` | Flows defined in code: name, description, categories, tags, switch | 1 | imported |
| `skills/<name>.md` | Skills | 1 | imported |
| `categories.yaml` | Categories | 7 | imported |
| `schedules.yaml` | Schedules | 2 | imported |
| `reference.yaml` | Tools, prompt guardrails, how code flows start and what they take | 12 tools, 3 guardrails | read-only |
| `schemas/` | JSON Schema of every file |  | generated |
| `manifest.json` | Format, source, checksum, counts, what is not covered |  | generated |

## Editing

- **A crew is one file**: the crew's fields, then `agents` (role, goal, tools, limits, and the backstory as block text)
  and `tasks` in the order they run (agent, expected output, and the instructions with their `{placeholders}`).
- **Skills** are Markdown: the front matter holds the fields, the body the instructions.
- **A value left out is its default** (`schemas/` has every default): no model means the crew's default model, no
  `enabled` means switched on, and so on.
- **Crews defined in code** (`report`) keep their structure in the SEO agent's code: change their
  agents' role, goal, backstory, model, limits and tools (from the crew's `code.allowed_tools`) and their tasks'
  instructions and editable expected outputs. An import saves the difference from the code as a new crew version. Adding
  or removing one of their agents or tasks is refused: duplicate the crew in the admin to change its structure.
- **Flows defined in code** are entries of `builtin-flows.yaml`; only their name, description, categories, tags and
  switch change. Crews and flows made here or in the admin (`definition: spec`) are complete and can be added, changed
  and removed.
- **Removing a file** removes nothing on the site, unless the import is run with removal switched on
  (it never removes what is defined in code or shipped with the CMS).
- **No secrets**: keys and tokens never belong here; an export redacts anything that looks like a credential and says so.

## Checks

`schemas/` has the JSON Schema of every file kind. Every import checks the files' schemas, that every reference
resolves (a crew's agents and tasks, a flow's crews, a schedule's flow, a skill's agents, categories and sources), that
no id is used twice, and then asks the SEO agent to check every crew and flow it would save. An import is a plan first
(added, changed, unchanged, in conflict, removed), applied in one transaction, and verified afterwards.

Format 3 (`moks-crewai-bundle`). The CMS also imports format 2 (a folder per collection, a file per agent and task)
and the one-file export of earlier versions (`moks-crewai-config`).
