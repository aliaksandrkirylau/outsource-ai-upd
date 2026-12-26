# Example: the stack rules of a voice project in agents and skills

What one project (realtime voice agents in Python on a managed media service, a Java backend, Terraform on a cloud account, a CI server besides GitHub) added on top of the stack-neutral core. No session reads this file: take the idea, write your own rule in one line.

| Kind of rule | Slot in the core |
|---|---|
| Card rules, negative criteria | `.claude/agents/planner.md` §Rules for the card |
| Checklist items | `.claude/agents/reviewer.md`, after item 11 |
| May run, never run | `.claude/agents/tester.md`, the comment under §What you may run |
| Topics for the stronger coder model | `/task` Step 4, the coder model line |
| Kinds of proof | `verification-before-completion` §What counts, rows of the table |
| Trap families | `systematic-debugging` §Known traps of this project |
| Branch, commit subject, install step | `kb/repos/<repo>.md` §Conventions and §Commands |

Repository short names (`orchestrator`, `voice-gw`, `backend`, `infra`) are stand-ins. Vendor tool rules and deploy denials: `guard-and-settings.md`.

## Conventions per repository

Branch `feature/PROJ-NNN-<kebab-description>`; commit subject `<type>(PROJ-NNN): <subject>` in three repositories, `PROJ-NNN: <Sentence>` in `backend`; protected besides the base branches: `release-*`, `hotfix/*`, `back-merge/*`. A fresh worktree has an empty virtual environment: install step `make -C <worktree> install`. One repository wanted a plan file per change, kept by the coder.

## planner

- Verification methods include "an eval set with the score to hold". A criterion that needs a real call is a manual check: environment, market or number, what to say, the log query, metric or trace to collect, what passes.
- Negative criteria for a change of what a caller hears: what must not be spoken (a second filler, a filler on a turn without a lookup, a line in another language, speech after an interruption), how long silence may last, what the caller hears when the model, speech to text, text to speech, the backend or a transfer is slow or fails.
- A config or infrastructure task: "the other environments are unchanged", "no running resource is replaced". A logging task: "no call text in production logs".
- A change of what a caller hears ships behind a config key: on in local and dev, off in stage and prod, off behaves as the base code. No key is a departure the developer decides at checkpoint 1.
- A new or changed log event names the log query a person will run and what each field reads on every kind of turn (a lookup, a still-checking line, a keypad turn, a recovered turn).
- Approach cites the repository's design records and `kb/areas/voice.md`, and names anything added between the end of the caller's turn and the first audio, with how it will be measured.

## reviewer

- Scope: in `orchestrator` a voice change stays inside the voice package.
- Realtime call handling: no synchronous call on the call path; every task started for a call is awaited or cancelled when it ends; no state leaks between calls; no reply for a turn the caller replaced; an interruption cancels the speech and the pending request; every wait ends in something the caller hears.
- What is spoken: the language follows the call and its market; product texts (a greeting, a legal sentence) unchanged; nothing spoken twice; a prompt change covered by a test or an eval case.
- Telephony: platform headers parsed tolerantly; a transfer has a path for rejection and timeout; room, dispatch and agent names are outside contracts; nothing assumes a trunk or number that exists only in dev.
- Backend: fail-fast configuration, the error-handling pattern, wire types in the adapters, migrations safe on existing data. Terraform: formatted, valid, no running resource replaced, no environment root mixed up, narrow permissions.
- Privacy and observability: production logs carry lengths, never text; nothing said on a call is published to the room; egress is allow-listed; events carry the call context; for each new log event, the query and what each field reads per kind of turn.
- Latency: nothing added before the first audio without a measurement; no two waits in sequence that can run together; no client or connection built per turn.
- Team gates: eval cases added means the eval baseline rewritten in the same change.

## tester

- May run: the voice-layer evals against their baseline; read-only log queries when the developer has signed in.
- Never: a real or simulated phone call, a harness that spends model minutes, a worker started against live systems, Terraform beyond formatting and validation.
- A lower eval score than the baseline is a defect even when the unit tests pass. Neighbour to rerun: the other voice mode.

## /task

- Most criteria about what a caller hears end as `MANUAL` (a real call, a deploy to dev, the contact-centre side): expected, not a failure.
- Signs of `high` added to `.claude/rules/kb-conventions.md` §Risk and proof levels (stronger coder model, card review): turn-taking and interruptions, the realtime session state machine, SIP and transfer, the worker lifecycle (drain, scale-in, a lost worker), cancellation of asynchronous work, logging of what a caller says, Terraform. In `voice-gw` and `orchestrator` most cards, so checkpoint 1 named the model.
- A check of the CI server outside GitHub is read by the developer unless its log is reachable.

## verification-before-completion

| Claim | Proof | Not proof |
|---|---|---|
| The voice layer did not get worse | the eval sets against their recorded baseline, set by set | unit tests alone |
| A spoken line is right | a test that asserts the exact sequence of what is said; deployed: the transcript lines of a real call | reading the prompt |
| A model-driven behaviour holds | the harness counts against the baseline, over several cases and languages | one call, one language |
| A call or a handover works | a real call placed by the developer: call id, market, what was heard, the log query; for a handover also the contact-centre side | a smoke test, the transfer event was sent |
| A Terraform change is safe | formatted, valid, and a plan read by a person that replaces no running resource | `validate` alone |

## systematic-debugging

- Config: a deployed overlay replaces the file's value; a failed reload keeps the previous config.
- Identity: a cloud profile that points at another account; exported credentials that make unit tests read a deployed config.
- Turn order: an endpointing threshold; an interruption during a filler; an event after the hang-up.
- Silence and language: a provider error with no spoken fallback; a worker lost mid-call; a speech-recognition language that differs from the answering voice.
- Telephony: a dispatch rule that does not match; a header encoded differently; an address not on the trunk's allow-list.
- Observability: production logs hold lengths where dev logs hold text.
- The hops of a call: the contact-centre platform, SIP, the media service, the gateway worker, the backend, the orchestrator. Compare with another market or the other voice mode. A default spoken line that covers a broken path is a new bug.

## Other skills and rules

- `/checkup`, facts with copies: media project and cloud account identifiers (`kb/environments.md`), voice mode and models per environment, limits of the voice channel (`kb/areas/voice.md`).
- `/demo-prep`: the cloud sign-in and a test number before the review; recorded evidence where a live call is too risky. `/daily-prep`: a planned deploy to shared dev goes into FYI.
- `jira-intake`: the board was defined by a label; the sprint call also returned other boards' sprints; a list query never asked for the sprint field (every past sprint comes back).
- Personal data never kept: caller phone numbers, call transcripts with personal details.
- The developer's chat habits (at most four short lines, topics joined with "btw", softened suggestions) went into `kb/people.md` and `kb/comms.md`, not into the rule file.
