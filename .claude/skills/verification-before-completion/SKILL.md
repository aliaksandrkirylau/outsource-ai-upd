---
name: verification-before-completion
description: Use before claiming that work is done, fixed, working or passing. Requires running the real check in this session and reading its output and the actual data before any success claim. Evidence before assertions.
user-invocable: false
---

# Verification before completion

**Rule:** no "done", "fixed", "works" or "passes" without fresh evidence from this session.

The traps this guards against: a unit test that passes while the caller still hears the wrong thing; a prompt change judged by reading the prompt; one lucky call taken as proof; a check that was green yesterday or on another commit; a report from another agent that says "tested"; a merged change taken as a deployed one.

## The gate

Before any success claim:
1. Identify the command, test, query or call that proves it.
2. Run it now, fully. If you may not run it (`CLAUDE.md` §Hard limits) or cannot, it is not verified: say so.
3. Read the whole output: exit code, counts, and the actual data (the lines asserted, the transcript lines, the numbers).
4. Does it confirm the claim? If not, state the real status with the evidence. If yes, state the claim with the evidence.

## What counts

The commands of each repository live in `kb/repos/<name>.md` §Commands, with what each needs. The shape of the proof:

| Claim | Proof | Not proof |
|---|---|---|
| Tests pass | the test run now: N passed, 0 failed, coverage at or above the repository's gate, delta against the baseline | an earlier run, CI of another commit, "should pass" |
| Lint and types are clean | the linter and the type check, each exit 0, plus the pre-commit checks where they run only before a push | "the formatter will fix it" |
| The voice layer did not get worse | the eval sets against their recorded baseline, set by set; a lower score is a regression | unit tests alone |
| A spoken line is right (text, language, said once) | a test that asserts the exact sequence of what is said or asked of the model; for a deployed change, the transcript lines of a real call | reading the prompt or the instruction |
| Something is not said or does not happen | a test that drives the event sequence and asserts the absence; for a deployed change, the turn records of a call that would have shown it | "the flag is set", "the branch is not reached" |
| Turn order and interruptions are handled | a test with the events out of order and a controlled clock; for a deployed change, the turn records and metrics of the call | a test that waits real time and happens to pass |
| Latency did not regress | numbers before and after from the same harness or the same metric, with date and how they were obtained | "the change is small" |
| A model-driven behaviour holds | the harness run with its counts (completed, wrong actions) against its baseline, over several cases and languages | one call, one prompt, one language |
| A call works end to end | a real call on the named environment: call id, market, what was heard, the log query and its result (the developer places the call) | the post-deploy smoke alone, a simulated turn |
| A handover works | the transfer result recorded by the gateway and the backend, and what happened on the contact-centre side (the developer observes) | the transfer event was sent |
| A config key is in effect | the value as the loaded configuration of the target environment shows it, with the deployed overlay considered | the YAML diff |
| A Terraform change is safe | formatted, valid, and a plan read by a person that shows no replacement of a running resource (the developer or CI runs the plan) | `validate` alone |
| A backend change works | the repository's test task green, with the specific test named | it compiles |
| Bug fixed | the original reproduction rerun, now correct (a failing test first) | code changed |
| Nothing else broke | the full checks of every touched layer, compared with the baseline | "the change was small" |
| The pipeline is green | the checks of the pushed commit as the pull request shows them, every required one | the local run |
| It is live | the environment's running version or task revision read back, matching the merged commit | the pull request is merged |

## Red flags: stop and verify

"should", "probably", "seems to", "looks correct", a claim before any run, an exit code read without the output, one call or one language standing in for many, trusting a previous note or another agent's report, a partial check standing in for a full one.

## When something cannot be verified

If a check needs what Claude may not do or cannot reach (a real call, a deploy, a credential, a stage or prod system, the contact-centre side), say so explicitly: "not verified: <reason>". The tester turns it into a manual check for the developer, with the steps and the evidence to collect. Never imply success to fill the gap.
