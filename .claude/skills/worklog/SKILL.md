---
name: worklog
description: >-
  Closes the working day by writing or completing kb/worklog/YYYY-MM-DD.md: what was
  done per Jira ticket, the hours per ticket, and short English texts ready to paste
  into a Jira worklog or to say at the stand-up. Use at the end of the day, or when the
  developer asks, in any language, to log the day or what was done today.
argument-hint: "[YYYY-MM-DD, default today] [day off]"
---

# /worklog

Date: from `$ARGUMENTS`, or today. If the arguments say the day is off, write `Hours: 0` and `Day: day off` and stop.

## Gather

- `kb/worklog/<date>.md` if it exists (the docs-keeper adds a bullet per task during the day).
- Task files in `kb/tasks/` whose Approval, rounds or Final report carry this date: `grep -l "<date>" kb/tasks/*.md`.
- Git, read-only, per repository of `kb/repos/README.md`: my commits of the day (`git -C product/<repo> log --all --since=<date> --until=<next day> --author=<the email in CLAUDE.md §Project> --oneline`).
- My pull requests touched that day, per repository (`gh pr list --repo Acme/<repository> --author @me --state all --search "updated:<date>" --json number,title,state,url`).
- `kb/meetings/<date>-*.md`.
- `kb/actions.md`: rows closed on this date.
- Decisions, questions or sources added with this date (`grep -n "<date>" kb/decisions.md kb/open-questions.md kb/sources/README.md`).
- What the developer did in this conversation that left no file (meetings, reviews of other people's pull requests, reading, setup). Ask in one line if the day looks incomplete, and ask for the hours per ticket when the developer has not given them.

## Write

`kb/worklog/<date>.md`, in the structure of `kb/templates.md` §Worklog day:
- `Hours:` the day's total (the working-day value in `CLAUDE.md` §Project unless the developer says otherwise), `Day:` weekday and "working day".
- `## By ticket`: one row per ticket with its hours and what was done, in a few words an engineer of the team understands. The hours are the developer's. When the developer gave none, propose a split of the day's total by the traces of the day and write `proposed` in the `Hours` cell after the number until the developer confirms. Work without a ticket (meetings, onboarding, reviews for others) is a row `no ticket`.
- `## Summary`: 3 to 6 bullets, each one sentence (two at most), plain English for a teammate: what moved, what was found, what is blocked and on whom. Ticket keys are fine. No ID of this knowledge base, no mention of agents or of this setup, no em or en dashes. Merge bullets that say the same thing.
- `## Refs`: one line `Refs:` with task files, meeting files and pull requests, for agents only.

## History of the folder

After the day's file is written, save the state of the working folder in its own local repository (`CLAUDE.md` §Git): `git status --short` first; when it lists changes, `git add -A` and then, as a separate call, `git commit -F <a file with the one-line message>`, the message being `kb: YYYY-MM-DD, <what changed in a few words>` (for example `kb: 2026-11-25, PROJ-123 in progress, two questions answered`). Both calls ask. No trailer, no remote, never a publish. If the developer declines, say in one line that the day is not saved in the history.

## Reply (the developer's language)

- The table by ticket.
- Paste-ready English blocks: one line per ticket for the Jira worklog (`<hours> h: <what was done>`), and the summary as a short text for the stand-up or the chat. The developer logs the time in Jira; Claude never does.
- One line on anything you were unsure about.

## Never

Invent work that has no trace; write hours the developer did not give without marking them `proposed`; write to Jira.
