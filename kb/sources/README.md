# Sources index

Purpose: one ID per source, so every fact in `kb/` can cite where it comes from, and one place that says how to cite and which source wins when two disagree.
Written by: `/process-meeting` (new documents), `/checkup` (dates). Last updated: YYYY-MM-DD.

## How to cite

| Source | Cite as | Note |
|---|---|---|
| Code or configuration in a team repository | `<repo>:<path>`, with `:<line>` when it helps | As read at the commit in `kb/repos/<repo>.md` §Facts, row `Read at` |
| Pull request | `<repo>#<number>` | |
| Jira ticket | its key (`PROJ-NNN`) | A status is cited with the date it was read |
| Confluence item | `CF-<ID>`, with `§<section>` when it helps | The row in `kb/sources/confluence-index.md` says when it was read. `CF-<ID> (excerpt)` when only the search excerpt was seen |
| Local document | `S-NN §<section>` | Index below; the original stays in `docs/` |
| Transcript | `S-NN HH:MM:SS` | The timestamp of the block |
| Meeting record, task card | the file path under `kb/` | |
| Decision | `D-NNN` | |

`<repo>` is the short name of `kb/repos/README.md`.
Index cells: `Source` the document's path in `docs/` or the family it names (a Markdown or text original has no extract: the row points to it), `Read on` the date the source was read, `State when read` its version or its own date as the document states it, else `undated`.
Originals in `docs/` are read-only. Files here are text extracts for agents; if one conflicts with its original, the original wins. Extract header: `kb/templates.md`.

## Priority when sources conflict

1. Code and configuration in the team repositories, at the commit read. What is deployed beats the file in the repository for "what runs now".
2. Rules and design records inside the repositories (their `CLAUDE.md` or `AGENTS.md`, decision records).
3. Jira tickets: the description is a claim, the acceptance criteria are the ask.
4. Confluence, the newest page first. A page marked proposed or draft is a proposal.
5. Documents in `docs/` and personal notes.

Never resolve a conflict silently: log it in `kb/discrepancies.md`.

## Index

| ID | Source | Kind | Read on | State when read | Authoritative for |
|---|---|---|---|---|---|
