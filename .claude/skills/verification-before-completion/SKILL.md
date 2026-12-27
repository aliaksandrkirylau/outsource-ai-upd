---
name: verification-before-completion
description: Use before claiming that work is done, fixed, working or passing. Requires running the real check in this session and reading its output and the actual data before any success claim. Evidence before assertions.
user-invocable: false
---

# Verification before completion

**Rule:** no "done", "fixed", "works" or "passes" without fresh evidence from this session.

The traps this guards against: an endpoint that answers 200 with empty or wrong data; a permission check that "is wired" but never denies; a test suite that was green yesterday; a report from another agent that says "tested".

## The gate

Before any success claim:
1. Identify the command, request or scenario that proves it.
2. Run it now, fully. For the full checks a valid receipt is the same as a run now: `sh .claude/scripts/py.sh .claude/scripts/checks.py status --dir product` compares the code on disk with the code of the last green run. If you may not run it or cannot, it is not verified: say so.
3. Read the whole output: exit code, counts, and the actual data.
4. Does it confirm the claim? If not, state the real status with the evidence. If yes, state the claim with the evidence.

## What counts

The project's commands live in `product/CLAUDE.md` §Commands. The shape of the proof:

| Claim | Proof | Not proof |
|---|---|---|
| Tests pass | the test run: N passed, 0 failed, delta against the baseline | an earlier run without a valid receipt, "should pass" |
| It builds | type check, tests and the production build, each exit 0 | lint alone |
| Endpoint works | a real request (test client or curl with a session) and the expected body | status 200, "the route exists" |
| Access is enforced | the allowed user gets the data AND a user without the grant is refused, through the UI, the direct URL and the API | a decorator in the code |
| Sign-in works | the full flow against a local mock or the real identity provider, session set, user created once | "the settings are in place" |
| Page renders correctly | a browser test run or a screenshot of the actual page with real seed data | the component compiles |
| A side effect is recorded (audit row, email, job) | the record read back after the action, including the refusal cases | the call exists in the code |
| Bug fixed | the original reproduction rerun, now correct | code changed |
| Nothing else broke | the full checks of every touched layer, compared with the baseline | "the change was small" |

## Red flags: stop and verify

"should", "probably", "seems to", "looks correct", a claim before any run, a status code read without the body, trusting a previous note or another agent's report, a partial check standing in for a full one.

## When something cannot be verified

If a check needs something agents cannot reach (a server, a paid service, a real mailbox, a token), say so explicitly: "not verified: <reason>". It goes into the report of the task, with the step by which the user can see it. Never imply success to fill the gap.
