---
paths:
  - "kb/**"
---

# Knowledge base conventions

The knowledge base is written for agents. Optimize for exact lookup, not for reading top to bottom. Router: `kb/README.md`.

## Reading

- Read only what the task needs. Start from `kb/README.md`.
- Never read `kb/decisions.md`, `kb/worklog/` or `kb/meetings/` whole: grep by ID or date (`grep -n "^### D-" kb/decisions.md`, `grep -n -A 12 "^### D-005" kb/decisions.md`).
- `kb/archive/` holds closed items moved there by `/checkup`. Read it only to look up an ID that is not in its home file.
- A statement in a document is a claim, not proof. Where the code and a document disagree, the code is right and the gap is logged.

## Every file

- Starts with a title and a header: `Purpose:`, `Written by:`, `Last updated: YYYY-MM-DD`. Update `Last updated` on every edit.
- Field labels, table headers and status words are character-exact and never bold: skills grep for them.

## IDs

- Prefixes and homes: `kb/README.md` §IDs. Take the next free number, counting `kb/archive/` too; never reuse or renumber.
- A removed item keeps its row with a status (`dropped`, `superseded by ...`). Closed rows and superseded decisions may later be moved verbatim to `kb/archive/<same file name>` by `/checkup`, with an `Archived` date; nothing is ever deleted.
- Every reference to another item uses its ID. This holds for files written for agents; anything the developer reads puts the words first and the ID in brackets (`.claude/rules/writing-style.md` §Text the developer reads).

## Sources

- Every fact cites where it comes from: `S-NN §Section`, `S-NN HH:MM:SS` for a transcript, a meeting file, a task file or a decision ID.
- A requirement without a source is not allowed. Unclear items become a question (`Q-NN`).
- A value no source gives yet (a budget, a date, an owner, where the product runs) is written `unknown (Q-NN)` with that question logged: never a guess, never a `{{PLACEHOLDER}}` left in place.
- A customer request for something new is a `scope-request` in `kb/backlog.md` until the developer decides. It never goes straight into requirements or the plan.
- `docs/` holds customer originals as received. `/process-meeting` may add a new file there (a customer document, a raw meeting transcript in `docs/meetings/`) and converts documents into `kb/sources/`; it never edits one. Moves, renames and deletions in `docs/`: only a full `/checkup` or the developer (`CLAUDE.md` §Permissions).

## Changing things

- Append-only: `decisions.md`, `worklog/`, `meetings/`, `sent-messages.md` (add, never rewrite; a changed decision gets a new entry and the old one `Status: superseded by D-NNN`; the one exception: the verbatim archive move of a superseded decision, see IDs).
- `meetings/` holds the record only: what was said, answered, decided and promised (`## Notes`). Drafts and briefings never go there. Something learned later the same day is added to that day's file under a new dated sub-heading, not put in a new file.
- `prep/` holds the developer's briefings (`daily.md`, `demo.md`). Each run overwrites the file. Nothing there is a source of facts: never cite it, never read it for history.
- Stale content inside an append-only file is never edited or annotated. `/checkup` flags it (file §Section, what is stale, where the current fact lives) and the developer decides whether anything is done.
- Status tables (`open-questions.md`, `actions.md`, `risks.md`, `discrepancies.md`, `backlog.md`, `delivery-plan.md`, `requirements.md`): edit the row in place.
- A status-table cell holds the current state: at most two sentences plus the source (a meeting file, a decision ID). Never append a dated history to a cell: the history is already in `meetings/`. When the state changes, replace the cell text.
- No running notes above a table: a file header explains the columns and nothing else.
- A number (a count, a duration, a limit) is written with its date and how it was obtained, or marked as a target.
- Nothing secret or personal goes into `kb/`: no tokens, keys or passwords, no personal data of the customer's users. The names of secrets and settings are fine.
- One fact lives in one place. When a fact changes, update that place and every row that lists it in `Affects` or references its ID.
- When a question is answered: fill `Answer` and `Answered`, set `answered`, then apply the answer to every file in its `Affects` column, and say which files changed.
- A question the customer cannot answer yet: Status `deferred`, the reason in `Answer`, a new date in `Send on`. A question settled without the customer's answer (the developer decided, or it no longer matters): Status `closed`, with who settled it and why in `Answer`.
- A decision gets a D-NNN only when someone may want to reopen it later, when another task must respect it, or when it changes scope, security, what the customer sees, or how we work. Implementation details (a timing value, a helper's place, a library internal) stay in the task file's reports.
- After any change to a status table run `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` from the working folder and fix what it reports.

## Status words

| File | Values |
|---|---|
| `open-questions.md` | open, sent, deferred, answered, closed |
| `actions.md` | open, done, dropped |
| `risks.md` | open, watching, closed |
| `discrepancies.md` | open, resolved, noted |
| `backlog.md` | open, planned, done, dropped |
| `delivery-plan.md`, `requirements.md` | todo, in-progress, blocked, done, dropped (requirements with priority `out` have no status) |
| `decisions.md` | proposed, accepted, superseded by D-NNN |
| `tasks/T-NNN-*.md` | see §Task card |

## Risk and proof levels

`Risk:` in the card header (the planner proposes it, the developer approves it with the card) decides which roles a task goes through.

| Risk | When | Path |
|---|---|---|
| `small` | One module, easy to undo, nothing new comes in from outside, none of the signs below | coder, then the reviewer, who also confirms the criteria. No tester |
| `normal` | Everything else; also a card without the field | coder, then reviewer and tester at the same time |
| `high (<the sign>)` | One sign is enough: sign-in, sessions, access rights or secrets; money; deleting, migrating or possibly losing data; several users or processes changing the same data; files, links or messages accepted from outside; an outward effect that cannot be undone | The reviewer checks the card before checkpoint 1, then coder, then reviewer and tester at the same time |

In doubt: the higher level. A task found to carry a sign during the work moves up; it never moves down.

`check:` in an acceptance criterion says what proves it:

| check | The proof |
|---|---|
| `auto` | An automated test. Whoever verifies reads the test, confirms that it would fail without the behaviour, and finds it in the green run. No second run by hand |
| `run` | The running system: a request, a page, a command, with the actual output read. Also a criterion without the field |
| `risk` | Access, money, loss of data, concurrency: exercised independently by running it, even when an automated test exists |

## Task card

One writer per header field and per section; nobody edits another role's part.

| Writer | Writes |
|---|---|
| orchestrator (`/task`), alone | `Status:`, `Blocked from:`, `Model:`, `Confirmed:`, `Done:`; `## Approval`; in `## Card` only the criterion a remark at checkpoint 2 changes or adds |
| planner | Creates the card from `kb/tasks/_template.md`; `## Card`; `Risk:`, `Week:`, `Estimate:`, `Requirements:`, `Depends on:`, `Decisions in force:`, `Created:` |
| coder, reviewer, tester | Their own section only (`## Implementation report`, `## Review`, `## Test protocol`), one `### Round N` block per round |
| docs-keeper | `## Final report`; no header field |

| Card status | Plan row in `delivery-plan.md` |
|---|---|
| `DRAFT` (the planner wrote it), `CONFIRMED` (the developer approved it at checkpoint 1) | `todo` |
| `IN-PROGRESS`, `READY-FOR-CHECK` (the checkpoint 2 report is out) | `in-progress` |
| `DONE` (the developer accepted and the commit is pushed) | `done (YYYY-MM-DD)` |
| `BLOCKED: Q-NN` (`Blocked from:` holds the status the card had) | `blocked` |

The orchestrator sets the card, the docs-keeper sets the row in the same step.

An acceptance criterion no source covers ends in `(assumed)`, its question stands under `### Open questions` as `- AC-N (assumed): ...`, and from `CONFIRMED` on `## Approval` holds `- Assumptions logged:` with the Q-NN of every assumed AC (`kb_lint.py` checks all three). How a card is resumed from each status: the task skill, §Resuming a task.
