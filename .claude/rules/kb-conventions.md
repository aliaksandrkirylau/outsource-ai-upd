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
- One fact lives in one place. When a fact changes, update that place and every row that lists it in `Affects` or references its ID.
- When a question is answered: fill `Answer` and `Answered`, set `answered`, then apply the answer to every file in its `Affects` column, and say which files changed.
- A question the customer cannot answer yet: Status `deferred`, the reason in `Answer`, a new date in `Send on`. A question settled without the customer's answer (the developer decided, or it no longer matters): Status `closed`, with who settled it and why in `Answer`.
- A decision gets a D-NNN only when someone may want to reopen it later, when another task must respect it, or when it changes scope, security, what the customer sees, or how we work. Implementation details (a timing value, a helper's place, a library internal) stay in the task file's reports.
- After any change to a status table run `python3 -I .claude/scripts/kb_lint.py` from the working folder and fix what it reports.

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
| `tasks/T-NNN-*.md` | DRAFT, CONFIRMED, IN-PROGRESS, READY-FOR-CHECK, DONE, BLOCKED |
