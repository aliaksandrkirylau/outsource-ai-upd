# Knowledge base router

Purpose: tells an agent which file answers which question, who may write it, and how IDs work.
Written by: docs-keeper and the skills. Last updated: 2026-11-23.

Read only the files your task needs. Large append-only files (`decisions.md`, `worklog/`, `meetings/`): grep by ID or date, do not read whole.
Conventions for writing here: `.claude/rules/kb-conventions.md` (loads automatically for `kb/**`).

## Where to find what

| Question | File |
|---|---|
| What is the project, who is who, what does a term mean | `overview.md` |
| What must the platform do, and how important is it (core, stretch, out) | `requirements.md` |
| What is planned this week, what is the next task, what the next demo shows | `delivery-plan.md` |
| What has been decided, and why | `decisions.md` |
| What do we still need from the customer | `open-questions.md` |
| Who promised what and by when (the developer's to-dos, the customer's promises) | `actions.md` |
| What the developer really sent to the customer, word for word (also the tone reference for drafts) | `sent-messages.md` |
| Where do sources contradict each other | `discrepancies.md` |
| What can go wrong, what blocks us, what tech debt we carry | `risks.md` |
| Ideas, post-MVP items, scope requests, findings outside a task | `backlog.md` |
| Spec, review, tests and report of one task | `tasks/T-NNN-*.md` (template `tasks/_template.md`) |
| The structure of a worklog day, a meeting record, a source extract | `templates.md` |
| What was done on a given day (for the customer) | `worklog/YYYY-MM-DD.md` |
| What was said, answered and decided at a meeting | `meetings/YYYY-MM-DD-<type>.md` (record only) |
| The developer's latest briefing for the daily or the demo | `prep/daily.md`, `prep/demo.md` (overwritten on every run; never a source of facts) |
| Original customer documents as text | `sources/README.md` (index S-NN) |
| Closed items (answered or closed questions, done actions, resolved discrepancies, closed risks, done or dropped backlog, superseded decisions) | `archive/`: only to look up an ID not found in its home file |

## IDs

| Prefix | Meaning | Lives in |
|---|---|---|
| S-NN | Source document | `sources/README.md` |
| FR-NN, NFR-NN | Functional and non-functional requirement | `requirements.md` |
| D-NNN | Decision | `decisions.md` |
| Q-NN | Open question to the customer | `open-questions.md` |
| A-NN | Action item: a promise or to-do with an owner and a due date | `actions.md` |
| X-NN | Discrepancy between sources | `discrepancies.md` |
| B-NN, R-NN, TD-NN | Blocker, risk, tech debt | `risks.md` |
| BL-NN | Backlog item | `backlog.md` |
| T-NNN | Task | `delivery-plan.md` (list), `tasks/` (detail) |
| E-NN | Estimate line, when the project has a presale estimate | the estimate's extract in `sources/` |

IDs are never reused or renumbered. A removed item keeps its ID with a status such as `dropped` or `superseded`. `/checkup` moves closed items to `archive/`; the next free number counts the archive too.

## Who writes what

| File | Writers |
|---|---|
| `sources/` | `/process-meeting` |
| `meetings/` | `/process-meeting` (Notes) |
| `prep/` | `/daily-prep` (`daily.md`), `/demo-prep` (`demo.md`) |
| `sent-messages.md` | `/process-meeting`, `/daily-prep` (after the developer confirms sending) |
| `actions.md` | `/process-meeting` (new and closed items), docs-keeper |
| `worklog/` | docs-keeper (a bullet per task), `/process-meeting` (a bullet per meeting), `/worklog` (end of day) |
| `tasks/T-NNN-*.md` | planner (Card), orchestrator `/task` (Approval section and the Status line), coder, reviewer and tester (their own sections only), docs-keeper (Status and Final report) |
| `open-questions.md` | docs-keeper, `/process-meeting` (answers, `sent` confirmations for messages sent outside the daily), `/daily-prep` (sets `sent` after the developer confirms sending) |
| `delivery-plan.md` | docs-keeper, `/process-meeting` (dates, unblocked tasks) |
| `archive/` | docs-keeper on a `/checkup` brief (moves only) |
| everything else | docs-keeper and `/process-meeting` |

Launching agents: `/task` launches planner, coder, reviewer, tester and docs-keeper; the other skills (including `/checkup`) may launch docs-keeper for mechanical updates.

`docs/` (customer originals): content is never edited. `/process-meeting` may add a file as received; a full `/checkup` may move, rename or delete after the developer's approval (`CLAUDE.md` §Permissions).

Check after any change to a status table: `python3 -I .claude/scripts/kb_lint.py` (run from the working folder).
