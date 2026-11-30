# <repo>: <one line on what the repository is>

Purpose: notes on one team repository, so no agent has to rediscover it: what it is, how to run and check it, the team's conventions, what must not be touched. The repository's own `CLAUDE.md` or `AGENTS.md` holds the team's rules and wins over this file.
Written by: docs-keeper (after tasks: baseline, traps, commands that changed), `/checkup` (state when read). Last updated: YYYY-MM-DD.

<!-- TEMPLATE for kb/repos/<repo>.md. Section names are read by the agents: keep them character-exact.
     Cite the code as `<repo>:<path>` (line when it helps), pull requests as `<repo>#<number>`.
     Excerpts and pointers, not copies of the repository's own documents. -->

## Facts

| Field | Value | Source |
|---|---|---|
| Path | `product/<repo>/` | |
| GitHub | `<org>/<repo>` | |
| Read at | `<branch>` at `<commit>`, YYYY-MM-DD | |
| Base branch for task branches | | |
| Pull request target | | |
| Way to production | | |
| Language and runtime | | |
| Package and build tool | | |

## Layout

| Path | What lives there |
|---|---|

## Team rules for agents

Where the team's rule files are and the rules that bind every change. Which of the team's skills may be used: `kb/repos/team-skills.md` only, no verdict here.

## Commands

The check matrix. `Needs`: `offline`, `network`, a sign-in the developer makes, `secrets`, or `not verified`.

| Command | Layer | What it checks or does | Needs |
|---|---|---|---|

## Baseline

The state of the checks before a task starts, so the tester judges only the delta. A red check is recorded with its cause (the code, or this machine).

| Check | Result | Commit | Date |
|---|---|---|---|

## Conventions

Branch name, commit subject, pull request title and body, merge method, reviewers and required checks, each with a source in the repository's history or rule files.

## Do not touch

Files and areas that need a separate task and the developer's consent.

## Dangerous commands

Named one by one. Claude never runs them.

| Command | What it does | Who runs it |
|---|---|---|

## Known traps

One line each: the symptom, the real cause, how to check. The team's own list comes first; add a trap here when a new one bites.

## In flight

Open pull requests and work of other people that touch the same code. A snapshot of the date in the header.

## Not verified

What these notes claim without a check run on this machine.
