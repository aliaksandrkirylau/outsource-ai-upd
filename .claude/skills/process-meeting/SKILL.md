---
name: process-meeting
description: >-
  Turns a meeting transcript or notes, answers from the customer (chat, email), or a
  new customer document into knowledge base updates (meeting notes, answered
  questions, decisions, requirements, discrepancies, risks, plan changes, scope
  requests, action items, sent messages). Use after any meeting with the customer, when the developer pastes a transcript
  or customer answers, or when a new document lands in docs/, or when the developer
  says a prepared message was sent, whatever the language of the request.
argument-hint: "[path to transcript, notes or document | nothing if pasted]"
allowed-tools: Bash(sh .claude/scripts/py.sh ${CLAUDE_SKILL_DIR}/scripts/extract.py *), Bash(sh .claude/scripts/py.sh .claude/scripts/kb_lint.py*)
---

# /process-meeting

Input: `$ARGUMENTS` (a path) or the text the developer pasted. Files in English; your reply in the developer's language (`CLAUDE.md` §Always).

## Step 1: identify the input

| Input | Goes to |
|---|---|
| Meeting transcript or notes (daily, demo, other) | `kb/meetings/YYYY-MM-DD-<type>.md`, section `## Notes` |
| Answers from the customer (chat, email, or relayed by the developer) | The `## Notes` of that day's meeting file if one exists (daily, demo), under a new dated sub-heading; `kb/meetings/YYYY-MM-DD-answers.md` only when the day has no meeting file |
| New customer document in `docs/` | `kb/sources/S-NN-<slug>.md` plus a row in `kb/sources/README.md` |
| Confirmation that a prepared message was sent (the sent text or the Q IDs, and the day) | `kb/open-questions.md` and `kb/sent-messages.md`: no meeting file |

If a meeting is mentioned but no text was given, ask the developer to paste it. Do not proceed on memory.

A raw transcript or notes file given as a path outside this folder (for example in `~/Downloads`): copy it unchanged to `docs/meetings/YYYY-MM-DD-<type>-<transcript|notes>.<ext>` and cite that copy in the Notes. Copy only; never edit, rename or delete anything that is already in `docs/` (`CLAUDE.md` §Permissions). The copy asks the developer for one confirmation.

## Step 2: new document (only for documents)

- `.docx`, `.pptx`, `.xlsx`: `sh .claude/scripts/py.sh ${CLAUDE_SKILL_DIR}/scripts/extract.py "<path>"`. Write the output into `kb/sources/S-NN-<slug>.md` under the source extract header of `kb/templates.md` (Source ID, Original, Kind, Authoritative for, Extracted).
- PDF or image: read it with the Read tool and write a structured transcription (tables of screens, steps, facts) with the same header.
- Markdown or text: no extract; add an index row that points to the original (`Extract` and `Date` cells: `kb/sources/README.md` §Index).
- The index row in `kb/sources/README.md` has 7 cells: `ID`, `Source`, `Kind`, `Date`, `Read on`, `Extract`, `Authoritative for`. `Read on` is the date of the extract.
- The same document read again (its original changed after `Read on`): refresh the extract and set `Read on` to today. A new version of an existing source: a new S-NN and extract, the old row's `Authoritative for` becomes `superseded by S-NN`; diff the content for changes.
Then treat the document's content like meeting content from Step 3 on.

## Step 3: extract (read the whole input first)

Read, before writing: `kb/open-questions.md` (rows not `answered` or `closed`), `kb/actions.md` (open rows), `kb/decisions.md` headings (`grep -n "^### D-"`), `kb/requirements.md`, `kb/delivery-plan.md` Tasks table, `kb/risks.md`.
Then list:
- **Answers**: which Q-NN each answer settles (quote or paraphrase with the source).
- **Customer decisions**: agreed, confirmed or chosen things.
- **New facts**: constraints, systems, names, dates.
- **Scope requests**: anything new or changed in what to build. These are never applied directly.
- **Action items**: owner, action, due date.
- **Risks or blockers** raised or removed.
- **Conflicts** with what the knowledge base says.

## Step 4: apply

Follow `.claude/rules/kb-conventions.md`.
- Meeting file (structure: `kb/templates.md` §Meeting record): write `## Notes` with the lists above (decisions, answers with Q IDs, facts, scope requests, action items). The file holds the record only: no Prep, no drafts.
- `open-questions.md`: Answer, Answered date, Status `answered`; then update every file in the row's `Affects` (requirements, plan, decisions, risks, discrepancies). The `Answer` cell is the current state in at most two sentences plus the meeting file as source; the story of how it got there stays in the meeting file. Replace the cell text, never append to it.
- `open-questions.md`, the customer cannot answer yet: Status `deferred`, the reason in `Answer`, a new `Send on`. Settled without the customer (the developer decided, or it no longer matters): Status `closed`, who and why in `Answer`.
- `sent-messages.md`: every message the developer confirms as sent, appended verbatim with its date, addressee, channel and the Q-NN it covers. The text is what really went out: never record a draft as sent. If it was not pasted, ask for it once; without it write "text not given".
- `actions.md`: every action item as a row (owner, action, due date, source). An action that the input shows as done: Status `done`. An existing open row that this input repeats is updated, not duplicated.
- `open-questions.md`, sent confirmation: set the matched `open` rows to `sent` with the date in `Sent` (the day the developer gives, else today). Match by the sent text or the IDs; ask when a row is unclear. Rows already `sent` or `answered` stay as they are.
- `open-questions.md`, answer to a row still `open`: record the answer as usual. Set `Sent` only to a day the developer gave; never invent it, and say in the report that `Sent` is unknown.
- `decisions.md`: a customer decision is a new `accepted` entry (Decided by: the customer person; Source: the meeting file). If it reverses an existing decision, mark that one `superseded by D-NNN`. Log only real decisions (`.claude/rules/kb-conventions.md` §Changing things): a confirmation of something already decided is not a new entry.
- `requirements.md`: add or change a requirement only when the customer stated it explicitly; the source is the meeting file. Anything else is a scope request.
- `backlog.md`: every scope request as a `scope-request` row.
- `discrepancies.md`: new conflicts as rows; conflicts now settled get `resolved`.
- `risks.md`: blockers removed get `closed` with the reason; new ones added.
- `delivery-plan.md`: date changes, tasks unblocked (`blocked` to `todo`), a `Needs` question now answered. A task whose card is `BLOCKED` keeps its row: `/task T-NNN` lifts that block, say so in your reply. Do not reorder or re-scope tasks: propose that in your reply. Never propose a cut or a split because of a date.
- `overview.md`: people, contacts, glossary, current state facts; a placeholder the input settles is replaced, one it leaves open becomes `unknown (Q-NN)`.
- New questions that came up: new Q rows (`open`, a `Send on`).
- Today's worklog: one plain bullet for the meeting if it is not there yet (a new file leaves `Hours:` empty for `/worklog`).
- Last: run `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` and fix what it reports.

## Step 5: report to the developer (the developer's language, short)

Follow `.claude/rules/writing-style.md` §Text the developer reads: words first, the ID in brackets, no ID lists. At most 15 lines before any draft.

1. What was settled: answers and decisions, one line each, in words.
2. Waiting for your decision: scope requests and proposed plan changes, each with a recommendation. Leave out if none.
   The input added or changed three or more requirements: one more line, that `/checkup requirements` reads the whole list for gaps and contradictions before the plan is drafted or changed.
3. Your new to-dos, with the due date.
4. Paste-ready follow-up message (English, in the developer's voice: read `kb/sent-messages.md` first), only if the meeting needs one.

Do not list the files you changed; name a file only when the developer must look at it.

## Never

Edit, move, rename or delete anything in `docs/` (adding a file as received is the only write); write a Prep or a draft into `kb/meetings/`; apply a scope request without the developer's decision; delete rows or rewrite decisions; send anything to the customer.
