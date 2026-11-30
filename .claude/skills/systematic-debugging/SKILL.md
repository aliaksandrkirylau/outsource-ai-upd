---
name: systematic-debugging
description: Use for any bug, failing test, wrong or missing speech, silence on a call, unexpected latency or other unexpected behaviour, before proposing a fix. Especially for silent failures such as a call that goes quiet, a reply in the wrong language, a line spoken twice or a config value that seems ignored.
user-invocable: false
---

# Systematic debugging

**Rule:** no fix without the root cause. A symptom fix is a failure.

## Known traps of this project

Check first the repository's own list (`AGENTS.md` or `CLAUDE.md`, section Known traps, where it has one) and `kb/repos/<name>.md` §Known traps: they hold the traps that have already bitten on this stack. Report a new trap in your findings (one line: the symptom, the real cause, how to check); the docs-keeper adds it to `kb/repos/<name>.md`. The team's files are never edited for this.

Families worth a first look in this product (`kb/voice.md` and `kb/architecture.md` for the parts named):
- The config is not what runs: a deployed overlay replaces the file's value; a failed reload silently keeps the previous config; a flag is read once at process start; a local `.env` is read only by the local config.
- The wrong environment or identity: an AWS profile that points at another account than assumed, or a profile name the tooling expects and this machine lacks; exported cloud credentials that make unit tests read a deployed config; a bare `python3` instead of the project's interpreter; a virtual environment that belongs to another checkout.
- Turn order and timing: a reply for a turn the caller has already replaced; an endpointing or turn-detection threshold; an interruption during a filler; a line spoken twice; an event that arrives after the hang-up; a race between a timeout and a late answer; a test that passes only because it waits real time.
- Silence: a wait on an outside system with no timeout; an error swallowed inside a background task; a provider error with no spoken fallback; a worker that is drained or lost in the middle of a call.
- Language: an instruction that tells the model about a language change where there is none; the mapping from market to language; a speech-recognition language that differs from the voice that answers; a model that switches language inside an utterance.
- Telephony: a room name or dispatch rule that does not match; a header from the contact-centre platform that is missing or encoded differently than assumed; a transfer that is rejected or times out; an address that is not on the trunk's allow-list; signalling and media settings that differ between dev and the other environments.
- The backend boundary: a stream that ends early; a per-conversation token that expired; an event the backend renames on the way; two different timeouts on the two sides of one call.
- Observability that misleads: the wrong trace project or host; production logs that hold lengths where dev logs hold text; a metric derived from log lines whose shape changed; a dashboard that reads an old field name.
- Tooling: formatting and lint that run only before a push; a private API of a library patched in the code, broken by an upgrade; model weights that must be downloaded once; an image built for another architecture.
- A shared environment: dev runs whatever was deployed last, by anybody; "it worked yesterday" there often means somebody else's deploy.

## Phase 1: root cause

1. Read the full error and the actual output (the log lines of the call, the transcript, the turn record), not the code.
2. Reproduce reliably: a failing test that drives the same events, or the exact call scenario with its call id. Capture the exact input and output. Not reproducible: gather more data, do not guess.
3. Check the data directly when a result is empty or wrong: what configuration was loaded, which version was running, what the gateway sent and what came back.
4. Follow the call across its hops (the contact-centre platform, SIP, LiveKit, the gateway worker, the backend, the voice orchestrator, the tools behind it) and find the hop where it goes wrong. Investigate only that hop. Reading deployed systems is read-only (`kb/environments.md` §What Claude may read, and how).

## Phase 2: compare

Find a working example of the same kind (another market, the other voice mode, yesterday's version, a passing test next to the failing one) and list every difference.

## Phase 3: one hypothesis

State it: "X is the cause because Y." Test it with the smallest possible step, preferably outside the code (a log query, a single test, a config read). Wrong: form a new hypothesis; never stack changes.

## Phase 4: fix

1. A rerunnable reproduction first: a failing test or the exact scenario with its wrong output.
2. One fix at the root cause. No bundled improvements. No fallback that hides the failure (a default spoken line that covers a broken path is a new bug).
3. Verify with `verification-before-completion`: the reproduction, then the neighbours.
4. Three failed fixes: stop and question the design; report it instead of trying a fourth.

## Scope

Root-cause work surfaces other issues. Fix only the in-scope cause; report the rest as findings, with the ticket or person that owns them when known.
