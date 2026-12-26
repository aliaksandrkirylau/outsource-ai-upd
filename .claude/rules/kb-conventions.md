---
paths:
  - "kb/**"
---

# Knowledge base conventions

The knowledge base is written for agents. Optimize for exact lookup, not for reading top to bottom. Router: `kb/README.md`.

## Reading

- Read only what the task needs. Start from `kb/README.md`. One section of a long file: `sh .claude/scripts/py.sh .claude/scripts/kb_section.py <file> <section name>`.
- Never read `kb/decisions.md`, `kb/worklog/` or `kb/meetings/` whole: grep by ID or date (`grep -n "^### D-" kb/decisions.md`, `grep -n -A 12 "^### D-NNN" kb/decisions.md`).
- `kb/archive/` holds closed items moved there by `/checkup`. Read it only to look up an ID that is not in its home file.
- A statement in a document is a claim, not proof. Where the code and a document disagree, the code is right and the gap is logged.

## Every file

- Starts with a title and a header: `Purpose:`, `Written by:`, `Last updated: YYYY-MM-DD`. Update `Last updated` on every edit.
- Field labels, table headers and status words are character-exact and never bold: skills grep for them.

## IDs

- Prefixes and homes: `kb/README.md` §IDs. Take the next free number, counting `kb/archive/` too; never reuse or renumber.
- A task has no number of ours: its ID is the key of its Jira ticket (`PROJ-NNN`), and Jira is the register. Another ticket is named by its key too; it is an outside reference, not an item of this knowledge base.
- A removed item keeps its row with a status (`dropped`, `superseded by ...`). Closed rows and superseded decisions may later be moved verbatim to `kb/archive/<same file name>` by `/checkup`, with an `Archived` date; nothing is ever deleted.
- Every reference to another item uses its ID. This holds for files written for agents; anything the developer reads puts the words first and the ID in brackets (`.claude/rules/writing-style.md` §Text the developer reads).

## Sources

- Every fact cites where it comes from, in the forms of `kb/sources/README.md` §How to cite: a file of a team repository, a pull request, a Jira key, a Confluence item, a source extract, a meeting file, a task file or a decision ID.
- A Jira ticket is a claim, not a specification: its acceptance criteria are the ask, its description may be behind the code. Thin or contradictory spots become questions, never guesses.
- A standing constraint (`kb/requirements.md`) without a source is not allowed, and neither is an acceptance criterion that no ticket, constraint or decision backs, except one marked `(assumed)` whose question is logged. Unclear items become a question (`Q-NN`).
- A value not known yet (a date, an owner, a URL) is written `unknown (Q-NN)` with its question logged: never left as a placeholder, never guessed.
- A request from a teammate or a stakeholder for something a ticket does not ask (heard in a meeting, a chat or a review) is a `scope-request` in `kb/backlog.md` until the developer decides. It never goes straight into a card, into requirements or into the plan; the ticket itself is changed in Jira by its owner.
- `docs/` holds documents as received. `/process-meeting` may add a new file there and converts documents into `kb/sources/`; it never edits one. Moves, renames and deletions in `docs/`: only a full `/checkup` or the developer (`CLAUDE.md` §Permissions).

## Changing things

- Append-only: `decisions.md`, `worklog/`, `meetings/`, `sent-messages.md` (add, never rewrite; a changed decision gets a new entry and the old one `Status: superseded by D-NNN`; the one exception is the verbatim archive move, see IDs).
- `meetings/` holds the record only: what was said, answered, decided and promised (`## Notes`). Drafts and briefings never go there. Something learned later the same day is added to that day's file under a new dated sub-heading.
- `prep/` holds the developer's briefings (`daily.md`, `review.md`). Each run overwrites the file. Nothing there is a source of facts: never cite it, never read it for history.
- Stale content inside an append-only file is never edited or annotated. `/checkup` flags it and the developer decides whether anything is done.
- Status tables (`open-questions.md`, `actions.md`, `risks.md`, `discrepancies.md`, `backlog.md`, `delivery-plan.md`, `requirements.md`): edit the row in place.
- A status-table cell holds the current state: at most two sentences plus the source. Never append a dated history to a cell: the history is in `meetings/`. When the state changes, replace the cell text.
- No running notes above a table: a file header explains the columns and nothing else.
- A number (a duration, a count, a threshold) is written with its date and how it was obtained, or marked as a target.
- Nothing secret and no personal data of the product's users goes into `kb/`: no tokens, keys or passwords, no personal records copied from a log, a ticket or a transcript. Names of secrets and parameters, account IDs and hostnames are fine.
- One fact lives in one place. When a fact changes, update that place and every row that lists it in `Affects` or references its ID.
- When a question is answered: fill `Answer` and `Answered`, set `answered`, then apply the answer to every file in its `Affects` column, and say which files changed.
- A question the person asked cannot answer yet: Status `deferred`, the reason in `Answer`, a new date in `Send on`. A question settled without an answer (the developer decided, the code settled it, or it no longer matters): Status `closed`, with who settled it and why in `Answer`.
- A decision gets a D-NNN only when someone may want to reopen it later, when another task must respect it, or when it changes scope, security, what a user of the product gets or how we work. Implementation details stay in the task file's reports. A decision of the team (a design record, a rule in a repository) is a source, cited as such, not a D-NNN.
- After any change to a status table run `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` from the working folder and fix what it reports.

## Status words

| File | Values |
|---|---|
| `open-questions.md` | open, sent, deferred, answered, closed |
| `actions.md` | open, done, dropped |
| `risks.md` | open, watching, closed |
| `discrepancies.md` | open, resolved, noted |
| `backlog.md` | open, planned, done, dropped |
| `delivery-plan.md` | todo, in-progress, in-review, blocked, done, dropped |
| `requirements.md` | in-force, proposed, dropped |
| `decisions.md` | proposed, accepted, superseded by D-NNN |
| `tasks/PROJ-NNN-*.md` | DRAFT, CONFIRMED, IN-PROGRESS, READY-FOR-CHECK, IN-REVIEW, DONE, BLOCKED |

Card status against the plan row:

| Card `Status:` | Means | Plan row |
|---|---|---|
| `DRAFT`, `CONFIRMED` | The card is being written; approved at checkpoint 1 | `todo` |
| `IN-PROGRESS`, `READY-FOR-CHECK` | In work; the checkpoint 2 report is out | `in-progress` |
| `IN-REVIEW` | Every pull request of the card is opened, not all are merged | `in-review` |
| `DONE` | Every pull request of the card is merged | `done` |
| `BLOCKED: Q-NN` | A person must answer first | `blocked` |

The orchestrator sets the card, the docs-keeper sets the row in the same step and reports it. The Jira move that fits each status: `kb/process.md` §Jira workflow.

## Risk and proof levels

`Risk:` in the card header (the planner proposes it, the developer approves it with the card) decides which roles a task goes through.

| Risk | When | Path |
|---|---|---|
| `small` | One module, easy to undo, nothing new comes in from outside, none of the signs below | coder, then the reviewer, who also confirms the criteria. No tester |
| `normal` | Everything else; also a card without the field | coder, then reviewer and tester at the same time |
| `high (<the sign>)` | One sign is enough: sign-in, access rights or secrets; money; deleting, migrating or possibly losing data; concurrency or the order of events; input accepted from outside; infrastructure and permissions; a contract another repository or team reads | The reviewer checks the card before checkpoint 1, then coder, then reviewer and tester at the same time |

In doubt: the higher level. A task found to carry a sign during the work moves up; it never moves down.

`check:` in an acceptance criterion says what proves it:

| check | The proof |
|---|---|
| `auto` | An automated test. Whoever verifies reads the test, confirms that it would fail without the behaviour, and finds it in the green run. No second run by hand |
| `run` | The running system: a request, a page, a command, with the actual output read. Also a criterion without the field |
| `risk` | Access, money, loss of data, concurrency: exercised independently by running it, even when an automated test exists |

## Task card: one writer per field and section

| Writer | Writes |
|---|---|
| orchestrator (`/task`), alone | Creates the card from `kb/tasks/_template.md`. Every header field except the planner's five; the sections `## Ticket` and `## Approval`; in `## Card` only a criterion that a remark at checkpoint 2 or in review changes or adds |
| planner | `## Card` and the header fields `Risk:`, `Repos:`, `Requirements:`, `Depends on:`, `Decisions in force:` |
| coder, reviewer, tester | Their own report section only (`## Implementation report`, `## Review`, `## Test protocol`) |
| docs-keeper | `## Final report` and `## Outgoing texts`; no header field |

- `Jira read:` holds date and time (`YYYY-MM-DD HH:MM`), `Jira updated:` the ticket's `updated` value at that read.
- `Blocked from:` holds the status a `BLOCKED` card had and is empty otherwise.
- `PR:` lists every pull request of the card with its state, which is one of `open`, `merged`, `closed` (`<repo>#<number> open, <repo>#<number> merged`); `none yet` before the first one.
- How a card is resumed from each status: the task skill, §Resuming a task.
