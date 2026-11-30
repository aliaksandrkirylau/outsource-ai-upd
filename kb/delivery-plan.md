# Delivery plan

Purpose: the local mirror of the developer's Jira tickets with what Jira does not hold: the order of work, the dependencies, what each ticket waits for. The orchestrator (`/task`) picks the next task from here.
Written by: docs-keeper (on a `jira-intake` brief and after every task), `/process-meeting` (date changes, unblocked tasks). Last updated: 2026-11-30.

## Assumptions

- Working day: 8 h (`CLAUDE.md` §Project). The developer's working hours and time zone: not known yet.
- Sprint length and naming: as read from the board (`CLAUDE.md` §Project), with the date of the reading.
- Estimates are Jira's Original estimate in hours, set by the person who runs the board. 8 h is one day.

Estimates and sprint dates come from Jira and belong to the team: they are mirrored here and facts about them are reported; scope is never changed on their account without the developer (`.claude/rules/writing-style.md` §Time and scope).

## Sprints

`Review`: the date of the sprint review, then `, held` once it took place. `/demo-prep` takes the next date that is not marked held. Until the team's review day is known it is the last day of the sprint. `jira-intake` keeps name, dates and goal in line with Jira.

| Sprint | Dates | Goal | Review | Notes |
|---|---|---|---|---|

## Milestones

Dates the team works towards (a go-live, a release), each with its source and how firm the source is.

| Milestone | Date | Source | Firm |
|---|---|---|---|

## Tasks

Jira owns the task list: a task is born there, and its ID is the ticket key (`PROJ-<number>`). The `jira-intake` skill reads the tickets assigned to the developer on the team's board (`CLAUDE.md` §Project) and brings this table in line; nothing here is ever written back to Jira.
Status (ours): `todo`, `in-progress`, `in-review` (the pull requests of the card are open; their numbers are in `Notes`), `blocked` (say on what in `Notes`), `done` (every pull request of the card merged), `dropped`. `Jira status` is the ticket's status as last read; the two differ on purpose, and `jira-intake` reports a mismatch with the move the developer should make.
Columns: `Repos` holds the short names of `kb/repos/README.md` the ticket touches, as far as known. `Sprint` holds the sprint number of the Sprints table, or `none` for a ticket outside a sprint. `Estimate` holds Jira's Original estimate in hours (`8 h`), or `none`. `Depends on` holds Jira keys only: tasks of this table or tickets of the Watched table. `Needs` holds only the questions whose answer the task cannot start without. `Notes` holds the current state in at most two sentences; history is in the task file.
Next task rule for `/task`: the first `todo` row, top to bottom, whose `Depends on` tickets are done (a task `done` here, a watched ticket Done in Jira) and whose `Needs` questions are `answered` or `closed`. Rows are kept in the intended order of work. The developer can override it.
The task detail file is `kb/tasks/PROJ-NNN-<slug>.md`, created by `/task` when the ticket is taken (status `DRAFT` until checkpoint 1).

| ID | Task | Sprint | Status | Jira status | Estimate | Repos | Requirements | Depends on | Needs | Notes |
|---|---|---|---|---|---|---|---|---|---|---|

## Watched tickets

Tickets of other people that a task of the table above depends on or collides with. `jira-intake` refreshes `Jira status` and `Checked`. A row leaves the table only through `/checkup` (archive) once no task names it.

| Key | Ticket | Owner | Jira status | Checked | Why watched |
|---|---|---|---|---|---|
