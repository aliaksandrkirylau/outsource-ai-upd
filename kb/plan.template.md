# Plan: <project>

<!-- Copied to kb/plan.md by the planner. The orchestrator (/build) alone changes Stage and Go, and through plan.py a task's Status, Commit and Check and the Timings.
     Labels and status words are read by .claude/scripts/plan.py: keep them as they are. Delete this comment in kb/plan.md. -->

- Stage: checkpoint
- Go: 
- Spec: docs/<file>
- Repository: <link> | none yet | local only

## Project

- What: <two or three sentences: for whom, the main scenario>
- Stack: <languages, framework, storage; one line why>
- Start: <the one command>
- Runs on: <this machine | the target>
- Outside services: <name, what for, name of its token>, or none
- Machine: <what is missing here and which check needs it>, or ready

## Questions

<!-- For the checkpoint: the question | recommended answer | what depends on it. Empty after the "go". -->

## Answers

<!-- What the user decided at the checkpoint, one line each. -->

## Assumptions

<!-- Decided without asking: what, why, how to change it. One line each; the run adds its own. -->

## Deploy

<!-- none, or: target, way in, domain, ports, paths, what already runs there (from guide/server-info.sh). No secrets. -->

## Tasks

Status: `todo`, `in-progress`, `done`, `blocked`. Top to bottom is the order of work; two tasks that share no file under Touches run at the same time.

| ID | Task | Risk | Depends on | Status | Commit |
|---|---|---|---|---|---|
| T-01 | Skeleton: start command, checks, first real test | normal | | todo | |

### T-01

- Goal: <what works afterwards, in the user's words>
- Touches: `<file>`, `<folder/>` (every one in backticks, new ones too)
- Key choice: <only where there is one: the choice and why>
- [ ] <statement> | expected: <result>

## Final check

<!-- Written by the orchestrator in the last phase: one line per step that is done, and the open points. -->

## Not built

<!-- Features of the spec left out, with the reason. -->

## Findings

<!-- Small problems seen on the way and not fixed, one line each. -->

## Timings

<!-- Written by plan.py: when each step started and ended. -->
