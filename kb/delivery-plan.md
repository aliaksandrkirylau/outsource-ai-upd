# Delivery plan

Purpose: the weekly plan, what each demo shows, and every task with status and dependencies. The orchestrator (`/task`) picks the next task from here.
Written by: docs-keeper (a task's row, in the same step in which `/task` changes the card's status), `/process-meeting` (date changes, unblocked tasks). Last updated: 2026-11-30.

## Assumptions

- {{WORKING_HOURS_DAYS_AND_TIME_ZONE}}
- {{BUDGET_AND_TARGET_DATES_WITH_THEIR_SOURCE}}
- {{HOW_WEEKS_RUN_FOR_EXAMPLE_FROM_DEMO_TO_DEMO}}

Estimates and dates in days only lay the work out over the days: they are never a limit and never a reason to cut, split or drop scope (`CLAUDE.md` §Always).

## Weeks and demos

`Demo`: the date, then `, held` once the demo took place. `/demo-prep` takes the next date that is not marked held.

| Week | Dates | Working days | Goal | Demo | What the demo shows |
|---|---|---|---|---|---|

## Customer milestones mapping

| Customer milestone | Date | Covered by |
|---|---|---|

## Tasks

Status: `todo`, `in-progress`, `blocked` (say on what in `Notes`), `done`, `dropped`.
Columns: `Estimate` holds the estimate line (E-NN) or `none`. `Depends on` holds task IDs only. `Needs` holds only the questions whose answer the task cannot start without. `Notes` holds the current state in at most two sentences; history is in the task file.
Next task rule for `/task`: the first `todo` row, top to bottom, whose `Depends on` tasks are `done` and whose `Needs` questions are `answered` or `closed`. Rows are kept in the intended order of work. The developer can override it.
The task detail file is `kb/tasks/T-NNN-<slug>.md`, created at checkpoint 1. Which row status goes with which card status: `.claude/rules/kb-conventions.md` §Task card.

| ID | Task | Week | Status | Estimate | Requirements | Depends on | Needs | Notes |
|---|---|---|---|---|---|---|---|---|
