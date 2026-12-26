---
name: verification-before-completion
description: Use before claiming that work is done, fixed, working or passing. Requires running the real check in this session and reading its output and the actual data before any success claim. Evidence before assertions.
user-invocable: false
---

# Verification before completion

**Rule:** no "done", "fixed", "works" or "passes" without fresh evidence from this session.

The traps this guards against: a success response with empty or wrong data; a test that passes while the behaviour is still wrong; a check that was green yesterday or on another commit; a report from another agent that says "tested"; a merged change taken as a deployed one.

## The gate

Before any success claim:
1. Identify the command, test, query or scenario that proves it.
2. Run it now, fully. For the full checks a valid receipt is the same as a run now: `sh .claude/scripts/py.sh .claude/scripts/checks.py status --dir <worktree>` compares the code on disk with the code of the last green run. If you may not run it (`CLAUDE.md` §Hard limits) or cannot, it is not verified: say so.
3. Read the whole output: exit code, counts, and the actual data.
4. Does it confirm the claim? If not, state the real status with the evidence. If yes, state the claim with the evidence.

## What counts

The commands of each repository live in `kb/repos/<repo>.md` §Commands, with what each needs. The shape of the proof:

| Claim | Proof | Not proof |
|---|---|---|
| Tests pass | the test run now: N passed, 0 failed, the repository's coverage gate met, delta against the baseline | an earlier run without a valid receipt, CI of another commit, "should pass" |
| A new test tests something | its failing run before the change, for the expected reason, then its passing run | a test that was never seen to fail |
| Lint and types are clean | the linter and the type check, each exit 0, plus the checks that run only before a push | "the formatter will fix it" |
| It builds | type check, tests and the build, each exit 0 | lint alone |
| A behaviour is right | a real call of the changed path (a test, a request, a command) and the expected data in the output | a status code, "the route exists", reading the code |
| Something does not happen, or access is refused | a test or request that drives the case and asserts the absence or the refusal | "the flag is set", "the branch is not reached" |
| A config key is in effect | the value as the loaded configuration of the target environment shows it | the diff of the config file |
| Performance did not regress | numbers before and after from the same harness or metric, with date and how they were obtained | "the change is small" |
| Bug fixed | the original reproduction rerun, now correct (a failing test first) | code changed |
| Nothing else broke | the full checks of every touched layer, compared with the baseline | "the change was small" |
| The pipeline is green | the checks of the pushed commit as the pull request shows them, every required one | the local run |
| It is live | the environment's running version read back, matching the merged commit | the pull request is merged |

<!-- Kinds of proof for the project's own stack go here as rows: guide/adapting.md, guide/examples/voice-project/agents-and-skills.md. -->

## Red flags: stop and verify

"should", "probably", "seems to", "looks correct", a claim before any run, an exit code read without the output, one case standing in for many, trusting a previous note or another agent's report, a partial check standing in for a full one.

## When something cannot be verified

If a check needs what Claude may not do or cannot reach (a deploy, a deployed system, a credential, another team's system), say so explicitly: "not verified: <reason>". The tester turns it into a manual check for the developer, with the steps and the evidence to collect. Never imply success to fill the gap.
