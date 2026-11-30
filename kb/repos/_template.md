# <short name>: <one line on what the repository is>

Purpose: my notes on one team repository, so no agent has to rediscover it: what it is, how to run and check it, the team's conventions, what must not be touched. The repository's own `CLAUDE.md` or `AGENTS.md` holds the team's rules and wins over this file.
Written by: docs-keeper (after tasks: baseline, traps, commands that changed), `/checkup` (state when read). Last updated: YYYY-MM-DD.

<!-- TEMPLATE for kb/repos/<short name>.md. Section names are read by the agents: keep them character-exact.
     Cite the code as `<short name>:<path>` (line when it helps), pull requests as `<short name>#<n>`.
     Excerpts and pointers, not copies of the repository's own documents. -->

## Facts

| Field | Value | Source |
|---|---|---|
| Path | `product/<full repository name>/` | |
| GitHub | `Acme/<full repository name>` | |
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

Where they are, the rules that bind every change, and which of the team's skills may be used.

## Commands

The check matrix. `Needs`: `offline`, `network`, `company network`, `AWS SSO <account>`, `secrets`, or `not verified`.

| Command | Layer | What it checks or does | Needs |
|---|---|---|---|

## Baseline

The state of the checks before any task of mine, so the tester judges only the delta.

| Check | Result | Commit | Date |
|---|---|---|---|

## Conventions

Branch name, commit message, pull request text, merge method, plan files, reviewers and required checks.

## Do not touch

Files and areas that need a separate task and the developer's consent.

## Dangerous commands

Named one by one. Claude never runs them.

| Command | What it does | Who runs it |
|---|---|---|

## Known traps

One line each: the symptom, the real cause, how to check. The team's own list comes first; add a trap here when a new one bites.

## In flight

Who works on what, open pull requests that touch the same code. A snapshot of the date in the header.

## Not verified

What these notes claim without a check run on this machine.
