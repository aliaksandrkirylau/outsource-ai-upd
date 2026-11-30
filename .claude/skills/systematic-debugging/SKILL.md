---
name: systematic-debugging
description: Use for any bug, failing test, wrong or empty data, or unexpected behaviour, before proposing a fix. Especially for silent failures such as a success response with wrong or empty data, a config value that seems ignored, or a check that passes locally and fails elsewhere.
user-invocable: false
---

# Systematic debugging

**Rule:** no fix without the root cause. A symptom fix is a failure.

## Known traps of this project

Check first the repository's own list (its `AGENTS.md` or `CLAUDE.md`, where it has one) and `kb/repos/<repo>.md` §Known traps: they hold the traps that have already bitten on this stack. Report a new trap in your findings (one line: the symptom, the real cause, how to check); the docs-keeper adds it to the notes. The team's files are never edited for this.

Families worth a first look (the parts named: `kb/architecture.md`):
- The config is not what runs: a deployed value overrides the file; a setting is read once at start; a local env file is read only locally.
- The wrong environment or identity: a profile or credential that points elsewhere than assumed; the wrong interpreter; dependencies installed for another checkout than this worktree.
- Order and timing: an event that arrives late, twice or out of order; a race between a timeout and a late answer; a test that passes only because it waits real time.
- Silent failure: a wait on an outside system without a timeout; an error swallowed in a background task; a fallback that hides a broken path.
- A boundary between two services or repositories: a field renamed on the way, different timeouts on the two sides, a contract one side changed.
- A library version: an API remembered from another version than the one the repository pins; an upgrade that broke a patched internal. Read the documentation of the pinned version.
- Observability that misleads: the logs of another environment; a dashboard or metric that reads an old field name.
- A shared environment runs whatever was deployed last, by anybody: "it worked yesterday" there often means somebody else's deploy.

<!-- Trap families of the project's own stack go here: guide/adapting.md, guide/examples/voice-project/agents-and-skills.md. -->

## Phase 1: root cause

1. Read the full error and the actual output (the log lines, the response, the data), not the code.
2. Reproduce reliably: a failing test or the exact scenario with known data. Capture the exact input and output. Not reproducible: gather more data, do not guess.
3. Check what changed around the failing area: `git log` and `git diff` of the path, dependency and config changes, what other people merged or deployed.
4. Check the data directly when a result is empty or wrong: which configuration was loaded, which version was running, what was sent and what came back.
5. Follow the request across its hops (`kb/architecture.md`) and find the hop where it goes wrong. Investigate only that hop. Deployed systems are read-only, and only the reads `kb/environments.md` lists.

## Phase 2: compare

Find a working example of the same kind (another path through the same code, yesterday's version, a passing test next to the failing one) and list every difference.

## Phase 3: one hypothesis

State it: "X is the cause because Y." Test it with the smallest possible step, preferably outside the code (a log query, a single test, a config read). Wrong: form a new hypothesis; never stack changes.

## Phase 4: fix

1. A rerunnable reproduction first: a failing test or the exact scenario with its wrong output.
2. One fix at the root cause. No bundled improvements. No fallback that hides the failure.
3. Verify with `verification-before-completion`: the reproduction, then the neighbours.
4. Three failed fixes: stop and question the design; report it instead of trying a fourth.

## Scope

Root-cause work surfaces other issues. Fix only the in-scope cause; report the rest as findings, with the ticket or person that owns them when known.
