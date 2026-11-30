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
argument-hint: "[path to transcript, notes or document | inbox | nothing if pasted]"
allowed-tools: Bash(python3 -I ${CLAUDE_SKILL_DIR}/scripts/extract.py *), Bash(python3 -I .claude/scripts/kb_lint.py*)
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
| `inbox` as the argument: the entries of the inbox digests `kb/inbox/YYYY-MM-DD.md` that carry no `processed` mark | Like answers from teammates: the digest is the source (cite `kb/inbox/YYYY-MM-DD.md HH:MM`). After applying an entry, add ` processed YYYY-MM-DD` at the end of its line; nothing else in a digest is changed |

If a meeting is mentioned but no text was given, ask the developer to paste it. Do not proceed on memory.

A raw transcript or notes file given as a path outside this folder (for example in `~/Downloads`): copy it unchanged to `docs/meetings/YYYY-MM-DD-<type>-<transcript|notes>.<ext>` and cite that copy in the Notes. Copy only; never edit, rename or delete anything that is already in `docs/` (`CLAUDE.md` §Permissions). The copy asks the developer for one confirmation.

## Step 2: new document (only for documents)

- `.docx`, `.pptx`, `.xlsx`: `python3 -I ${CLAUDE_SKILL_DIR}/scripts/extract.py "<path>"`. Write the output into `kb/sources/S-NN-<slug>.md` under the source extract header of `kb/templates.md` (Source ID, Original, Kind, Authoritative for, Extracted).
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
- `open-questions.md`: Answer, Answered date, Status `answered`; then update every file in the row's `Affects` (requirements, plan, decisions, risks, discrepancies). The `Answer` cell is the current state in at most two sentences plus the meeting file as source; the story of how it got there stays in the meeting file. Replace the cell text, never append to it.
- `open-questions.md`, the person asked cannot answer yet: Status `deferred`, the reason in `Answer`, a new `Send on`. Settled without an answer (the developer decided, the code settled it, or it no longer matters): Status `closed`, who and why in `Answer`.
- `sent-messages.md`: every message the developer confirms as sent, appended verbatim with its date, addressee, channel and the Q-NN it covers. The text is what really went out: the pasted text, or the entry the inbox monitor already appended from Slack or Teams (then do not append it a second time: name the Q-NN it covers in the report and set the question rows). Never record a draft as sent. If neither exists, ask for it once; without it write "text not given".
- `kb/comms/people/<first-last>.md`: when the text as sent differs from the draft in `outbox/`, add the differences to the section `## Draft vs sent` of the recipient's profile (one dated line each: what the draft did, what the developer did), and a new rule to `kb/comms/style.md` §Draft mistakes when the same change shows up for a second person.
- `actions.md`: every action item as a row (owner, action, due date, source). An action that the input shows as done: Status `done`. An existing open row that this input repeats is updated, not duplicated.
- `open-questions.md`, sent confirmation: set the matched `open` rows to `sent` with the date in `Sent` (the day the developer gives, else today). Match by the sent text or the IDs; ask when a row is unclear. Rows already `sent` or `answered` stay as they are.
- `open-questions.md`, answer to a row still `open`: record the answer as usual. Set `Sent` only to a day the developer gave; never invent it, and say in the report that `Sent` is unknown.
- `decisions.md`: only a decision of the developer about how we work or about a task's design becomes an entry (`accepted`, Decided by: the developer, Source: the meeting file). A decision of the team is a fact with a source: write it where it belongs (`kb/process.md`, `kb/voice.md`, `kb/architecture.md`, `kb/environments.md`) with the meeting file as its source, and if it reverses what a file says, update that file. Log only real decisions (`.claude/rules/kb-conventions.md` §Changing things).
- `requirements.md`: add or change a standing constraint only when the team stated it explicitly; the source is the meeting file. What a ticket must deliver is changed in Jira by the ticket's owner: here it is a scope request, with a drafted Jira comment for the developer if they want to raise it.
- `backlog.md`: every scope request as a `scope-request` row.
- Leave out what must not be kept: secrets, caller phone numbers, call transcripts with personal details (`.claude/rules/kb-conventions.md` §Changing things).
- `discrepancies.md`: new conflicts as rows; conflicts now settled get `resolved`.
- `risks.md`: blockers removed get `closed` with the reason; new ones added.
- `delivery-plan.md`: date changes, a `Needs` question now answered. A task that is `blocked` and has a card keeps its row: the block is lifted by `/task PROJ-NNN`, which sets the card and the row together (tell the developer to run it). Only a `blocked` task without a card goes back to `todo` here. Do not reorder or re-scope tasks: propose that in your reply, as a draft for the developer to raise.
- `overview.md` (current state, rhythm, links), `people.md` (people and ownership), `glossary.md` (terms).
- New questions that came up: new Q rows (`open`, a `Send on`).
- Today's worklog: one plain bullet for the meeting if it is not there yet.
- Last: run `python3 -I .claude/scripts/kb_lint.py` and fix what it reports.

## Step 5: report to the developer (the developer's language, short)

Follow `.claude/rules/writing-style.md` §Text the developer reads: words first, the ID in brackets, no ID lists. At most 15 lines before any draft.

1. What was settled: answers and decisions, one line each, in words.
2. Waiting for your decision: scope requests and proposed plan changes, each with a recommendation. Leave out if none.
3. Your new to-dos, with the due date.
4. Paste-ready follow-up message or Jira comment (English, in the developer's voice: `kb/comms/style.md` and the recipient's profile in `kb/comms/people/`), only if the meeting needs one.

Do not list the files you changed; name a file only when the developer must look at it.

## Never

Edit, move, rename or delete anything in `docs/` (adding a file as received is the only write); write a Prep or a draft into `kb/meetings/`; apply a scope request without the developer's decision; delete rows or rewrite decisions; send anything to anybody; write to Jira, Confluence or a chat.
