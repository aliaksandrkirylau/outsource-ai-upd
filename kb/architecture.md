# Architecture

Purpose: how the product is built today, so that no agent rebuilds it from the decision log or the code on every task: components and how they talk, data, external services, where it runs, conventions that cut across components.
Written by: docs-keeper, after an accepted task that changed the structure (the row is replaced in place, the task file is its source). Read by: planner, before it writes a card. Last updated: 2026-11-30.

Current state only. A row says what the code does now; where a row and the code disagree, the code is right and the row is fixed.
Not here: why something was chosen and what it replaced (`kb/decisions.md`, cited as D-NNN); commands, folder layout and code style (`product/CLAUDE.md`); what is planned or wished for (`kb/delivery-plan.md`, `kb/backlog.md`); secret values (the name of a setting is enough).
No dated history in a cell and no section per task. A number (a limit, a size, a timing) carries its date and how it was obtained, or is marked as a target.

## Components

| Component | What it does | Where in `product/` | Talks to, and how | Source |
|---|---|---|---|---|

## Data and storage

| Store or entity | What it holds | Owned by | Schema changes through | Source |
|---|---|---|---|---|

## External services

| Service | Used for | Called from | Stand-in for local runs | Source |
|---|---|---|---|---|

## Where it runs

One row for the local stack and one per deployed environment. The commands themselves are in `product/CLAUDE.md` §Commands.

| Environment | Where it runs | How a change gets there | Who can reach it | Source |
|---|---|---|---|---|

## Cross-cutting conventions

The structural ones that every new component must follow (for example how a request is authorised from end to end, how an error crosses a component boundary, how configuration reaches a component). Code style stays in `product/CLAUDE.md`.

| Topic | How it is done everywhere | Source |
|---|---|---|
