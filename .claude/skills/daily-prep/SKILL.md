---
name: daily-prep
description: >-
  Prepares the developer for the team's daily stand-up as a one-screen briefing built
  from Jira, git and the pull requests (done since the last stand-up, today, blockers
  and what is needed to continue, what to ask, FYI, where the sprint stands), plus
  paste-ready messages for the questions that can go in writing. Use before the daily,
  or when the developer asks, in any language, to prepare for the stand-up or what to
  say there.
argument-hint: "[YYYY-MM-DD, default today]"
---

# /daily-prep

Date of the daily: `$ARGUMENTS`, or today if empty. Files in English; your reply to the developer in the developer's language (`CLAUDE.md` §Always), with the briefing and the messages in English.

The developer speaks at the daily in their own words and wants one screen to glance at. Everything else stays in the knowledge base; the developer asks when more is needed. Follow `.claude/rules/writing-style.md` (§Text the developer reads, §Text for the team, §Time and scope).

## Gather (read only what is listed)

- Jira: run the `jira-intake` skill for the whole board (it brings the plan in line). Take from it the sprint (name, last day, goal), my tickets with their Jira status, what changed since the last run, and the status mismatches.
- Git, read-only, per repository of `kb/repos/README.md`: `git -C product/<repo> branch --show-current`, `git -C product/<repo> status --porcelain`, the task worktrees (`git -C product/<repo> worktree list`; for each under `product/task-worktrees/` its branch and `git -C <worktree> status --porcelain`: work in progress lives there, not in the clone), my commits since the last working day (`git -C product/<repo> log --all --since=<date> --author=<the email in CLAUDE.md §Project> --oneline`).
- Pull requests, per repository: mine that are open (`gh pr list --repo Acme/<repository> --author @me --json number,title,reviewDecision,statusCheckRollup,updatedAt,url`) and the ones that wait for my review (`gh pr list --repo Acme/<repository> --search "review-requested:@me" --json number,title,author,updatedAt,url`).
- The latest file in `kb/worklog/` before the daily's date, and today's if it exists.
- `kb/delivery-plan.md`: tasks `in-progress` and `in-review`, and the next task.
- `kb/open-questions.md`: rows `open` or `deferred` with `Send on` equal to the daily's date or earlier; rows `sent` more than 2 working days ago without an answer.
- `kb/actions.md`: rows `open` with the developer as owner that are due on the daily's date or earlier; rows `open` owned by somebody else that are overdue.
- `kb/risks.md`: blockers with Status `open`.
- `kb/inbox/`: the digests (`kb/inbox/YYYY-MM-DD.md`) written by the inbox monitor since the last daily: entries marked `urgent`, `needs-reply` or `answer` that `/process-meeting` has not taken yet (their line has no `processed` mark).
- Outlook calendar of the daily's date through the Microsoft 365 connector (`outlook_calendar_search`, read only): the developer's meetings with time and title. If the connector is not available, leave the line out and say so in the reply.
- For the messages of block 6: `kb/comms/style.md` and the profile of each addressee in `kb/comms/people/` (`.claude/rules/writing-style.md` §Text for the team).

## Produce

The whole briefing fits one screen: at most 22 lines before the messages. Bullets only: a short phrase, one sentence when the meaning needs it. Words first, the ticket key in brackets after ("the retries ticket (PROJ-123)"): the team speaks in keys, so they belong here. No ID of this knowledge base in blocks 1 to 5 (they are said aloud); in block 6 and in the notes to the developer such an ID goes in brackets after the words. Leave out an empty block, except Blockers: write "none".

1. **Status**: Done since the last daily (at most 4 bullets: merged, pushed, reviewed, found out); Today (at most 3); one line `Meetings:` with today's meetings from the calendar (time and title).
2. **Blockers and needs**: what stops the work, and any access, answer or review needed to continue, each with who can give it.
3. **Ask today**: at most 3 points to raise aloud, each with its addressee (`<name>: ...`). Only what is urgent or easier to settle by voice. A question unanswered for more than 2 working days goes here as a reminder, or into block 6.
4. **FYI**: at most 2 things the team should hear: a pull request that needs a reviewer, a deploy to the shared dev environment the developer plans (it must be announced), a finding that touches somebody else's ticket.
5. **Sprint**: one line: my tickets left in the sprint, hours estimated against hours logged, the sprint's last day. A second plain line with the numbers when a ticket will not fit.
6. **Chat later** (English, paste-ready, only if something should go in writing): the remaining questions, one message per addressee, in the developer's voice as that person's profile shows, at most two questions per message, with the tool (Slack or Teams) named. After each message, one line `Covers:` with each question in a few words and its ID in brackets.

In the reply only, in the developer's language, at most 4 lines: what in the inbox digests still waits for `/process-meeting inbox` (a count, and the urgent ones in words), the developer's own open to-dos that are due (`kb/actions.md`), and the Jira moves that are due (status mismatches from the intake), words first, the ID in brackets.

Not part of the briefing unless the developer asks: promises with their history, a list of every open question, checklists for calls, internal notes.

## Write

Overwrite `kb/prep/daily.md` with blocks 1 to 6 under the header `# Daily <date>` (`kb/prep/` is a scratch folder: `.claude/rules/kb-conventions.md`). Never write a Prep section into `kb/meetings/`: that folder holds only the record, written by `/process-meeting`.

Change question statuses only after the developer confirms the message was sent: then set those rows to `sent` with the date in `Sent`, and append the sent text to `kb/sent-messages.md` (ask for the text as sent if it was not pasted). A message the developer sent outside the daily is recorded by `/process-meeting`.

## Never

Send anything to anybody; write to Jira, Slack or GitHub; invent progress that has no trace in git, the pull requests, the worklog or the plan; dress up or play down whether a ticket fits its sprint: give the numbers.
