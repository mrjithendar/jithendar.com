---
crew: postmortem
key: analyse
agent: investigator
label: Analyse the incident
expected_output: "Analysis notes in Markdown: summary, impact, timeline table, detection, causal chain, contributing factors, fix, follow-ups, gaps."
context: []
---

Analyse the incident in the inputs block (topic, impact, timeline, cause, fix, followups, evidence). Work only from those notes.
Write compact Markdown notes for the writer:
1. Summary: two or three sentences on what broke, the visible effect and what fixed it.
2. Impact: who or what was affected, from when to when, with the numbers exactly as given; "not recorded" for anything the notes do not give.
3. Timeline: a table of time (in the time zone the notes use), event and evidence. Keep every timestamp exactly as written; never convert or round.
4. Detection: how the problem was noticed and how long after it started, if the notes say.
5. Causal chain: from the trigger to the visible symptom, one link per line, each marked "shown" (the evidence supports it) or "assumed" (stated without evidence).
6. Contributing factors: what made it worse or slower to fix.
7. Fix: the exact commands, configuration and pull requests from the notes, in the order they were applied.
8. Follow-ups: what changed afterwards and what is still open.
9. Gaps: the questions a reader will ask that the notes do not answer (a missing time, the exact error text, a version, how long recovery took).
Copy commands, error messages and log lines character for character. Never add a fact that is not in the notes.
