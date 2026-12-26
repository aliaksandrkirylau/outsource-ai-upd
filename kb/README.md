# Knowledge base router

Purpose: tells an agent which file answers which question, who may write it, and how IDs work.
Written by: docs-keeper and the skills. Last updated: YYYY-MM-DD.

Read only the files your task needs. Large append-only files (`decisions.md`, `worklog/`, `meetings/`) and the long tables (`discrepancies.md`, `glossary.md`, `sources/confluence-index.md`): grep by ID, term or date, do not read whole.
Conventions for writing here: `.claude/rules/kb-conventions.md` (loads automatically for `kb/**`).
Where a file here and the code disagree, the code is right and the gap goes into `discrepancies.md`.

## Where to find what

| Question | File |
|---|---|
| What is the project, what is the developer here to do, where things stand, the working rhythm, links | `overview.md` |
| Who is who: role, area, what to ask whom, how to write to that person | `people.md` |
| Which channel serves which audience, and the general style of a message | `comms.md` |
| What the developer really sent, word for word (also the tone reference for drafts) | `sent-messages.md` |
| What a term or an abbreviation means | `glossary.md` |
| Which components exist, what calls what, the main flows | `architecture.md` |
| The developer's own area in depth | `areas/<name>.md`: optional, not shipped. Created when the developer owns an area that needs more than `architecture.md` holds (a worked example: `guide/examples/`) |
| Environments, accounts and outside systems, where to look when something is wrong, what Claude may read and how, this machine | `environments.md` |
| How the team works across repositories: the Jira workflow and what each card status means there, releases and deploys, the definition of done | `process.md` |
| Which repositories exist, their base and protected branches, and per repository: commands, checks and their baseline, conventions, what not to touch, traps | `repos/README.md` (map), `repos/<repo>.md` (template `repos/_template.md`) |
| Which skills of the team repositories agents may use here, and which never | `repos/team-skills.md` |
| The rules every task must respect whatever its ticket says | `requirements.md` (standing constraints) |
| What is in this sprint and the next, what is the next task, in which order tickets are worked, what each waits for | `delivery-plan.md` |
| What the developer decided, and why | `decisions.md` |
| What is still needed from a person in the team | `open-questions.md` |
| Who promised what and by when (the developer's to-dos, what teammates promised) | `actions.md` |
| Where do sources contradict each other, and which one is taken as right | `discrepancies.md` |
| What can go wrong, what blocks the work, what tech debt is carried | `risks.md` |
| Findings outside a task, requests no ticket holds yet, ideas worth a ticket | `backlog.md` |
| Ticket snapshot, spec, review, tests, report and outgoing texts of one task | `tasks/PROJ-NNN-*.md` (template `tasks/_template.md`) |
| The structure of a worklog day, a meeting record, a source extract | `templates.md` |
| What was done on a given day, per ticket, with hours | `worklog/YYYY-MM-DD.md` |
| What was said, answered and decided at a meeting | `meetings/YYYY-MM-DD-<type>.md` (record only) |
| The developer's latest briefing for the daily or the sprint review | `prep/daily.md`, `prep/review.md` (overwritten on every run; never a source of facts) |
| Where a fact comes from: how to cite, which source wins | `sources/README.md` (index S-NN), `sources/confluence-index.md` (one row per Confluence item, cited as `CF-<ID>`, with the dates it changed and was read) |
| Closed items (answered or closed questions, done actions, resolved discrepancies, closed risks, done or dropped backlog, superseded decisions) | `archive/`: only to look up an ID not found in its home file |

## IDs

| Prefix | Meaning | Lives in |
|---|---|---|
| PROJ-NNN | Task: the key of its Jira ticket (notation: `CLAUDE.md` §Project). Jira is the register; `jira-intake` mirrors the developer's tickets. Any other ticket key in the text is an outside reference | `delivery-plan.md` (list), `tasks/` (detail) |
| S-NN | Source family or local source document | `sources/README.md` |
| CF-<ID> | A Confluence item, by its content ID | `sources/confluence-index.md` |
| NFR-NN | Standing constraint | `requirements.md` |
| D-NNN | Decision of the developer | `decisions.md` |
| Q-NN | Open question to a person in the team | `open-questions.md` |
| A-NN | Action item: a promise or to-do with an owner and a due date | `actions.md` |
| X-NN | Discrepancy between sources | `discrepancies.md` |
| B-NN, R-NN, TD-NN | Blocker, risk, tech debt | `risks.md` |
| BL-NN | Backlog item | `backlog.md` |

Code is cited as `<repo>:<path>` and a pull request as `<repo>#<number>` (`sources/README.md` §How to cite).
IDs are never reused or renumbered. A removed item keeps its ID with a status such as `dropped` or `superseded`. `/checkup` moves closed items to `archive/<same file name>` (the file is created when its first row arrives); the next free number counts the archive too.
None of these IDs except the ticket key ever leaves this folder.

## Who writes what

| File | Writers |
|---|---|
| `sources/` | `/process-meeting` (new documents), `/checkup` through the docs-keeper (dates and levels of the Confluence index) |
| `repos/` | docs-keeper (after a task: traps, commands, baseline; before a task: the refresh for the base commit), `/checkup` (state when read). `repos/team-skills.md`: `/claude-setup` only |
| `overview.md`, `people.md`, `comms.md`, `glossary.md`, `architecture.md`, `areas/`, `environments.md`, `process.md` | docs-keeper (what a task or a re-read page showed), `/process-meeting` (what the team said, with the meeting file as source; in `people.md` also how a sent message differed from its draft) |
| `meetings/` | `/process-meeting` (Notes) |
| `prep/` | `/daily-prep` (`daily.md`), `/demo-prep` (`review.md`) |
| `sent-messages.md` | `/process-meeting`, `/daily-prep` (after the developer confirms sending) |
| `actions.md` | `/process-meeting` (new and closed items), docs-keeper |
| `worklog/` | docs-keeper (a bullet when a task's pull requests open, one when they merge), `/process-meeting` (a bullet per meeting), `/worklog` (end of day: hours by ticket) |
| `tasks/PROJ-NNN-*.md` | orchestrator `/task` (creates the file; its header fields, the Ticket and Approval sections), planner (Card and its header fields), coder, reviewer and tester (their own sections only), docs-keeper (Final report, the file list under Outgoing texts). Field by field: `.claude/rules/kb-conventions.md` §Task card |
| `open-questions.md` | docs-keeper, `/process-meeting` (answers, `sent` confirmations for messages sent outside the daily), `/daily-prep` (sets `sent` after the developer confirms sending) |
| `delivery-plan.md` | docs-keeper (on a `jira-intake` brief and after tasks), `/process-meeting` (dates, unblocked tasks) |
| `archive/` | docs-keeper on a `/checkup` brief (moves only) |
| everything else | docs-keeper and `/process-meeting` |

Launching agents: `/task` launches planner, coder, reviewer, tester and docs-keeper; the other skills (including `/checkup` and `jira-intake`) may launch docs-keeper for mechanical updates.

`docs/` (documents as received): content is never edited. `/process-meeting` may add a file as received; a full `/checkup` may move, rename or delete after the developer's approval (`CLAUDE.md` §Permissions).
`outbox/` (texts that go out, per ticket) is not part of the knowledge base: the docs-keeper writes drafts there, the developer approves them at checkpoint 2, nothing is cited from there.

Check after any change to a table: `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` (run from the working folder).
