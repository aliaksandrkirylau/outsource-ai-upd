# Decision log

Purpose: every decision of the developer that is in force, so no agent reopens it: how this folder works, and choices made in tasks. Decisions of the team (ADRs, repository rules) are sources, cited as such; they are not entries here.
Written by: docs-keeper (decisions from tasks arrive as `proposed`, the developer accepts them at checkpoint 2), `/process-meeting` (a decision the developer states is `accepted` at once), the setup session (the decisions of the setup brief). Last updated: 2026-11-30.

Append-only. Never delete or rewrite an entry. To change a decision, add a new entry and set the old one's Status to `superseded by D-NNN`. `/checkup` may later move a superseded entry verbatim to `kb/archive/decisions.md`.
Status values: `proposed`, `accepted`, `superseded by D-NNN`. Kind values: `tech`, `scope`, `process`.
What deserves an entry: `.claude/rules/kb-conventions.md` §Changing things. Implementation details stay in the task file.
Grep: `grep -n "^### D-" kb/decisions.md` lists all; `grep -n -A 12 "^### D-NNN" kb/decisions.md` shows one.

Entry template:

```
### D-NNN: <short title>
- Status: proposed | accepted | superseded by D-NNN
- Date: YYYY-MM-DD
- Kind: tech | scope | process
- Decided by: <who>
- Decision: <one to three sentences>
- Why: <reason>
- Consequences: <what it implies, what it rules out, at least one cost>
- Source: <S-NN, meeting file, task file>
```
