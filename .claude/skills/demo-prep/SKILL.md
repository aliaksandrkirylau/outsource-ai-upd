---
name: demo-prep
description: >-
  Prepares the developer's part of the sprint review as a run sheet: what of the
  developer's tickets was finished in the sprint, what to show for each (a call
  scenario, a log query, a dashboard, a test run) with one line to say, and what is
  not done. Use the day before or on the day of the sprint review, or when the
  developer asks, in any language, to prepare the sprint review or the demo.
argument-hint: "[YYYY-MM-DD of the review, default the next review in the plan]"
---

# /demo-prep: the sprint review

Review date: `$ARGUMENTS`, or the next date in the `Review` column of `kb/delivery-plan.md` §Sprints that is not marked held. Until the team's review day is known, that is the last day of the sprint. Files in English; reply in the developer's language (`CLAUDE.md` §Always).

The developer shows their own tickets in their own words and wants a run sheet to follow: what to do, what to open, one line on what to say. No background, no analysis. The developer asks when more is needed. Follow `.claude/rules/writing-style.md` (§Text the developer reads, §Text for the team).

## Gather

- Jira: run the `jira-intake` skill for the whole board: the sprint (name, dates, goal), my tickets and their Jira status.
- `kb/delivery-plan.md`: my tasks `done` or `in-review` in this sprint.
- Final reports of those tasks (`kb/tasks/`): what works, which manual checks were done, what is not built.
- The pull requests of those tasks: merged or open (`gh pr view`). A merged pull request is not a deployed change: ask the developer which environment runs it; never assume.
- `kb/voice.md` and `kb/environments.md`: how a change can be shown (which environment runs which voice mode, the log group, the dashboard, how a test call is placed).
- `kb/prep/review.md` from the previous review, if it exists: reuse the commands that still hold. Check each reused command against `kb/repos/<name>.md` §Commands and `kb/environments.md`; never copy one blindly.
- `kb/open-questions.md`: `open`, `sent` or `deferred` rows that the review is a good moment to settle, because the people who can answer are in the room.

## Produce `kb/prep/review.md` (overwrite)

Header `# Sprint review <date>: <sprint name>`, then only these parts:

1. **In one breath**: two or three lines: the sprint goal and what of mine moved it.
2. **Before**: numbered, one command per code block, in order: what must be ready before the meeting (the developer's `aws sso login`, a deploy to dev by the developer, the browser tabs to open, a test number at hand) and the check that it is ready.
3. **Show**: per ticket, in the order of the story: `<title> (PROJ-NNN)` and its state (merged and running on dev, merged and not deployed, in review, not finished). Then numbered steps, one line each: what to do or open, then `Say:` with one short phrase. Anything to paste (a log query, a phone number, a test sentence) sits in a code block right under its step. Where the change is something that no longer happens (no second filler, no silence, no language switch), show the evidence before and after (log lines, a metric, a test). A step that depends on something not ready is marked `(skip if ...)`. Where a live call is too risky for the room, name the recorded evidence to show instead.
4. **Not done**: at most 5 bullets: what is not finished or not deployed, and what it waits for.
5. **Ask**: at most 3 questions for the people in the room, words first, the ID in brackets.

Nothing else goes into the file. Only on the developer's request: a list of everything merged in the sprint, a summary for the chat, a comparison with the sprint goal line by line.

Target size: one page for parts 3 to 5 together. Commands are exact and copy-paste ready: no placeholders except a phone number or a person's name.

## Dry run (only when the developer asks)

Run what can run locally and read-only: the tests, the log queries, the pages to open. Never place a call, never deploy, never start a worker. Fix the run sheet where a step or command is wrong. Report in the reply which steps passed, which changed and which only the developer can try; do not write results into the file.

## Reply (the developer's language, short)

The path of the run sheet, what the review shows in 2 to 3 lines, and anything that can break it, each with what to do. If `/checkup` has not run in this sprint, say so in one line.

## Never

Present as done what is not merged, or as live what is not deployed; deploy, place a call or start a worker yourself; send anything to anybody; write to Jira; write a Prep section into `kb/meetings/`.
