# Plan: <project>

<!-- Copied to kb/plan.md by the planner. The orchestrator (/build) alone changes Stage and Go, and through lane.py and plan.py
     a task's Status and Commit, the Waves and the Timings. Labels and status words are read by .claude/scripts/plan.py: keep them
     as they are. More than 4 waves: add `- Long chain: <reason>` to the list below. Delete this comment in kb/plan.md. -->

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

<!-- Decided without asking: what, why, how to change it. One line each; the run adds its own.
     One that concerns a single task ends with its ID in brackets, (T-04): only that coder gets it. -->

## Deploy

<!-- none, or: target, way in, domain, ports, paths, what already runs there (from guide/server-info.sh). No secrets. -->

## Boundaries

<!-- The contract between the tasks. The first task builds every line as a working stub; a later task rests on these lines
     and on no task beside it. Per module: its files, the public names with signatures, the shapes of the data that cross it
     (tables and fields, messages, events), the settings by name, where a route, handler or command is registered. -->

## Tasks

Status: `todo`, `in-progress`, `done`, `blocked`. The first task is the skeleton, wave 1; every other one rests on it and stands one wave behind its deepest dependency (`plan.py waves`). Up to four tasks that share no file under Touches run at the same time.

| ID | Task | Risk | Depends on | Status | Commit |
|---|---|---|---|---|---|
| T-01 | Skeleton: structure, data model, shared files, boundaries as stubs, start command, full checks | normal | | todo | |
| T-02 | <a slice that rests on the skeleton> | normal | T-01 | todo | |

### T-01

- Goal: <what works afterwards, in the user's words>
- Touches: `<file>`, `<folder/>` (every one in backticks, new ones too)
- Key choice: <only where there is one: the choice and why>
- [ ] <statement> | expected: <result>

## Coverage

<!-- One row per feature of the spec, in the spec's order and words, so that none is lost between the spec and the tasks.
     Built in: the tasks that build it, or `not built: <reason>`. Walk-through, written in the last phase: works, partial,
     missing, differs or not checked. Read by plan.py check. -->

| Feature of the spec | Built in | Walk-through |
|---|---|---|
| <feature> | T-02 | |

## Waves

<!-- Written by lane.py, one line per wave check: - Wave N | <from>..<to> | <tasks> | pending, ok, returned or known. -->

## Final check

<!-- Written by the orchestrator in the last phase: one line per step that is done, and the open points. -->

## Findings

<!-- Small problems seen on the way and not fixed, one line each. `README: <what>` is a line for the ship lane. -->

## Timings

<!-- Written by plan.py: when each step started and ended. -->
