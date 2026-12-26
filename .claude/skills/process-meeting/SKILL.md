---
name: process-meeting
description: >-
  Turns a meeting transcript or notes (daily, refinement, sprint review, retro, a sync),
  answers from teammates (a pasted chat thread, a Jira comment, an email), or a new
  document into knowledge base updates (meeting notes, answered questions, decisions,
  discrepancies, risks, plan changes, scope requests, action items, sent messages). Use
  after any meeting, when the developer pastes a transcript or somebody's answers, when a
  new document lands in docs/, or when the developer says a drafted message was sent,
  whatever the language of the request.
argument-hint: "[path to transcript, notes or document | nothing if pasted]"
allowed-tools: Bash(sh .claude/scripts/py.sh ${CLAUDE_SKILL_DIR}/scripts/extract.py *), Bash(sh .claude/scripts/py.sh .claude/scripts/kb_lint.py*)
---

# /process-meeting

Input: `$ARGUMENTS` (a path) or the text the developer pasted. Files in English; your reply in the developer's language (`CLAUDE.md` §Always).

## Step 1: identify the input

| Input | Goes to |
|---|---|
| Meeting transcript or notes (daily, refinement, review, retro, a sync) | `kb/meetings/YYYY-MM-DD-<type>.md`, section `## Notes` |
| Answers from teammates (a pasted chat thread, a Jira comment, an email, or relayed by the developer) | The `## Notes` of that day's meeting file if one exists, under a new dated sub-heading; `kb/meetings/YYYY-MM-DD-answers.md` only when the day has no meeting file |
| New document in `docs/` | `kb/sources/S-NN-<slug>.md` plus a row in `kb/sources/README.md` |
| Confirmation that a prepared message was sent (the sent text or the Q IDs, and the day) | `kb/open-questions.md` and `kb/sent-messages.md`: no meeting file |

If a meeting is mentioned but no text was given, ask the developer to paste it. Do not proceed on memory.

A raw transcript or notes file given as a path outside this folder: copy it unchanged to `docs/meetings/YYYY-MM-DD-<type>-<transcript|notes>.<ext>` and cite that copy in the Notes. Copy only; never edit, rename or delete anything that is already in `docs/` (`CLAUDE.md` §Permissions). The copy asks the developer for one confirmation.

## Step 2: new document (only for documents)

- `.docx`, `.pptx`, `.xlsx`: `sh .claude/scripts/py.sh ${CLAUDE_SKILL_DIR}/scripts/extract.py "<path>"`. Write the output into `kb/sources/S-NN-<slug>.md` under the source extract header of `kb/templates.md` (Source ID, Original, Kind, Authoritative for, Extracted).
- PDF or image: read it with the Read tool and write a structured transcription (tables of screens, steps, facts) with the same header.
- Markdown or text: no extract; add an index row that points to the original.
- A new version of an existing source: new extract, mark the old index row as superseded, and diff the content for changes.
Then treat the document's content like meeting content from Step 3 on.

## Step 3: extract (read the whole input first)

Read, before writing: `kb/open-questions.md` (rows not `answered` or `closed`), `kb/actions.md` (open rows), `kb/decisions.md` headings (`grep -n "^### D-"`), `kb/requirements.md`, `kb/delivery-plan.md` Tasks table, `kb/risks.md`.
Then list:
- **Answers**: which Q-NN each answer settles (quote or paraphrase with the source).
- **Team decisions**: agreed, confirmed or chosen things, with who decided.
- **New facts**: constraints, systems, names, dates.
- **Scope requests**: anything new or changed in what a ticket asks, or a wish no ticket holds. These are never applied directly.
- **Action items**: owner, action, due date.
- **Risks or blockers** raised or removed.
- **Conflicts** with what the knowledge base says.

## Step 4: apply

Follow `.claude/rules/kb-conventions.md`.
- Meeting file (structure: `kb/templates.md` §Meeting record): write `## Notes` with the lists above (decisions, answers with Q IDs, facts, scope requests, action items). The file holds the record only: no Prep, no drafts.
- `open-questions.md`: Answer (with the meeting file as source), Answered date, Status `answered`; then update every file in the row's `Affects`.
  A task card is never edited here: an answer that settles an assumed criterion (`Affects` names `PROJ-NNN AC-n`) goes into your report as a remark for that task (`/task PROJ-NNN` before its accept, `/task review PROJ-NNN` in review), or as a scope request once the task is done. Deferred and closed questions: `.claude/rules/kb-conventions.md` §Changing things.
- `sent-messages.md`: every message the developer confirms as sent, appended verbatim with its date, addressee, channel and the Q-NN it covers. The text is what really went out, as the developer pasted it. Never record a draft as sent. If the text was not given, ask for it once; without it write "text not given".
- `people.md`: when the text as sent differs from its draft, put what the developer changed into the recipient's `How to write` cell (the current state, two sentences at most). The same change for a second person goes into `kb/comms.md` §General style.
- `actions.md`: every action item as a row (owner, action, due date, source). An action that the input shows as done: Status `done`. An existing open row that this input repeats is updated, not duplicated.
- `open-questions.md`, sent confirmation: set the matched `open` rows to `sent` with the date in `Sent` (the day the developer gives, else today). Match by the sent text or the IDs; ask when a row is unclear. Rows already `sent` or `answered` stay as they are.
- `open-questions.md`, answer to a row still `open`: record the answer as usual. Set `Sent` only to a day the developer gave; never invent it, and say in the report that `Sent` is unknown.
- `decisions.md`: only a decision of the developer about how we work or about a task's design becomes an entry (`accepted`, Decided by: the developer, Source: the meeting file); log only real decisions (`.claude/rules/kb-conventions.md` §Changing things).
- A decision of the team is a fact with a source: write it where it belongs (`kb/process.md`, `kb/architecture.md`, `kb/environments.md`, `kb/areas/<name>.md` where one exists) with the meeting file as its source; if it reverses what a file says, update that file.
- `requirements.md`: add or change a standing constraint only when the team stated it explicitly; the source is the meeting file. What a ticket must deliver is changed in Jira by the ticket's owner: here it is a scope request, with a drafted Jira comment for the developer if they want to raise it.
- `backlog.md`: every scope request as a `scope-request` row.
- Leave out what must not be kept: secrets and personal data of the product's users (`.claude/rules/kb-conventions.md` §Changing things).
- `discrepancies.md`: new conflicts as rows; conflicts now settled get `resolved`.
- `risks.md`: blockers removed get `closed` with the reason; new ones added.
- `delivery-plan.md`: date changes, a `Needs` question now answered. A task that is `blocked` and has a card keeps its row: the block is lifted by `/task PROJ-NNN`, which sets the card and the row together (tell the developer to run it). Only a `blocked` task without a card goes back to `todo` here.
- Do not reorder or re-scope tasks: propose that in your reply, as a draft for the developer to raise.
- `overview.md` (current state, rhythm, links), `people.md` (people and ownership), `comms.md` (channels), `glossary.md` (terms).
- New questions that came up: new Q rows (`open`, a `Send on`).
- Today's worklog: one plain bullet for the meeting if it is not there yet.
- Last: run `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` and fix what it reports.

## Step 5: report to the developer (the developer's language, short)

Follow `.claude/rules/writing-style.md` §Text the developer reads: words first, the ID in brackets, no ID lists. At most 15 lines before any draft.

1. What was settled: answers and decisions, one line each, in words.
2. Waiting for your decision: scope requests and proposed plan changes, each with a recommendation. Leave out if none.
3. Your new to-dos, with the due date.
4. Paste-ready follow-up message or Jira comment (English, `.claude/rules/writing-style.md` §Text for the team), only if the meeting needs one.

Do not list the files you changed; name a file only when the developer must look at it.

## Never

Edit, move, rename or delete anything in `docs/` (adding a file as received is the only write); write a Prep or a draft into `kb/meetings/`; apply a scope request without the developer's decision; delete rows or rewrite decisions; send anything to anybody; write to Jira, Confluence or a chat.
