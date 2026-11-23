---
name: daily-prep
description: >-
  Prepares the developer for the daily check-in with the customer as a one-screen
  briefing (status, blockers and what is needed to continue, what to ask today,
  FYI), plus a paste-ready chat message for the questions that can go in
  writing. Use before the daily, or when the developer asks, in any language,
  to prepare for the daily or what to say there.
argument-hint: "[YYYY-MM-DD, default today]"
---

# /daily-prep

Date of the daily: `$ARGUMENTS`, or today if empty. Files in English; your reply to the developer in the developer's language (`CLAUDE.md` §Always), with the briefing and the chat message in English.

The developer speaks at the daily in their own words and wants one screen to glance at. Everything else stays in the knowledge base; the developer asks when more is needed. Follow `.claude/rules/writing-style.md` (§Text the developer reads, §Text for the customer).

## Gather (read only what is listed)

- The latest file in `kb/worklog/` before the daily's date, and today's if it exists.
- `kb/delivery-plan.md`: tasks `in-progress` and the next task.
- `kb/open-questions.md`: rows `open` or `deferred` with `Send on` equal to the daily's date or earlier; rows `sent` more than 2 working days ago without an answer.
- `kb/actions.md`: rows `open` with the developer as owner that are due on the daily's date or earlier; rows `open` owned by a person on the customer's side that are overdue.
- `kb/risks.md`: blockers with Status `open`.
- `kb/sent-messages.md`: the last 5 entries, for the tone of the chat message.

## Produce

The whole briefing fits one screen: at most 20 lines before the chat message. Bullets only: a short phrase, one sentence when the meaning needs it. Plain and non-technical. No task IDs and no tool names in blocks 1 to 4 (they are said aloud); in block 5 and in the notes to the developer an ID goes in brackets after the words. Leave out an empty block, except Blockers: write "none".

1. **Status**: Done since the last daily (at most 4 bullets); Today (at most 3).
2. **Blockers and needs**: what stops the work, and any access or answer needed to continue, each with who can give it.
3. **Ask today**: at most 3 points to raise aloud, each with its addressee (`Sam: ...`). Only what is urgent or easier to settle by voice. An unanswered question older than 2 working days goes here as a reminder, or into block 5.
4. **FYI**: at most 2 things the team should hear (a change, a finding, a date).
5. **Chat later** (English, paste-ready, only if something should go in writing): the remaining questions, one message per addressee, in the developer's voice, at most 5 points per message. After each message, one line `Covers:` with each question in a few words and its ID in brackets.

In the reply only, in the developer's language, at most 3 lines: the developer's own open to-dos that are due (`kb/actions.md`), words first, the ID in brackets.

Not part of the briefing unless the developer asks: promises with their history, plan against actual, reminders as a separate list, checklists for calls, internal notes.

## Write

Overwrite `kb/prep/daily.md` with blocks 1 to 5 under the header `# Daily <date>` (`kb/prep/` is a scratch folder: `.claude/rules/kb-conventions.md`). Never write a Prep section into `kb/meetings/`: that folder holds only the record, written by `/process-meeting`.

Change question statuses only after the developer confirms the message was sent: then set those rows to `sent` with the date in `Sent`, and append the sent text to `kb/sent-messages.md` (ask for the text as sent if it was not pasted). A message the developer sent outside the daily is recorded by `/process-meeting`.

## Never

Send anything to the customer; invent progress that is not in the worklog or the plan; comment on pace or remaining days.
