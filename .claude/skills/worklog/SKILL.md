---
name: worklog
description: >-
  Closes the working day by writing or completing kb/worklog/YYYY-MM-DD.md with a
  short, non-technical description of what was done, ready to send to the customer
  (time and materials, no tracker). Use at the end of the day, or when the developer
  asks, in any language, to log the day or what was done today.
argument-hint: "[YYYY-MM-DD, default today] [day off]"
---

# /worklog

Date: from `$ARGUMENTS`, or today. If the arguments say the day is off, write `Hours: 0` and `Day: day off` and stop.

## Gather

- `kb/worklog/<date>.md` if it exists (the docs-keeper adds a bullet per task accepted that day).
- Task files in `kb/tasks/` whose Approval, rounds or Final report carry this date: `grep -l "<date>" kb/tasks/*.md`.
- `kb/meetings/<date>-*.md`.
- `kb/actions.md`: rows closed on this date.
- Decisions, questions or sources added with this date (`grep -n "<date>" kb/decisions.md kb/open-questions.md kb/sources/README.md`).
- What the developer did in this conversation that left no file (setup, research, calls). Ask in one line if the day looks incomplete.

## Write

`kb/worklog/<date>.md`, in the structure of `kb/templates.md` §Worklog day:
- `Hours:` the working-day value in `CLAUDE.md` §Project (8 for a full-time developer), `Day:` weekday and "working day".
- `## For the customer`: 3 to 6 bullets, each one sentence (two at most). Plain English for a business reader: what users can now do, what was prepared, which meeting took place, what was clarified. No task IDs, no library or tool names, no AI, no internal file names, no em or en dashes. Merge bullets that say the same thing. Nothing that would raise "what does that mean?". A task whose card is not `DONE` is work in progress ("worked on ..."), never something users can do yet.
- `## Refs`: one line `Refs:` with task IDs and meeting files, for agents only.

## Reply (the developer's language)

Show the "For the customer" bullets as a paste-ready English block, the `Hours:` value you wrote, and one line on anything you were unsure about.

## Never

Invent work that has no trace; write hours other than the working-day value or 0 unless the developer says so.
