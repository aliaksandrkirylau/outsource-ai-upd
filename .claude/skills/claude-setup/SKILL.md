---
name: claude-setup
description: >-
  Setup mode: fixes or changes this Claude Code setup itself (CLAUDE.md, agents, skills,
  settings, hooks, scripts), never the product. Started only by typing /claude-setup.
argument-hint: "[problem seen | change wanted]"
disable-model-invocation: true
---

# /claude-setup: work on the setup, not on the product

Request: `$ARGUMENTS`. Empty: ask in one line what to fix or change. This session touches neither `product/` nor `kb/plan.md`.

1. **Understand.** What was expected, what happened, at which step. Evidence missing: ask for it, never fix from a guess.
2. **Cause.** Name the instruction, script or setting that produced it, with `file:line`, or the one that is missing. Grep the setup for every name the change touches.
3. **Propose** in the user's language: the cause, the change per file, what else must follow, what could break. A mechanical check (a permission rule, the commit check, `plan.py`, `setup_check.py`) is better than one more sentence. A Claude Code feature you are not sure of: look it up at code.claude.com/docs. Wait for the yes.
4. **Apply** in the style of the file: short, English, no em or en dash.
5. **Verify**: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; after a change to a script or hook, its tests; what only a new run shows: the exact command to try.
6. **Record** in `.claude/CHANGELOG.md`: what, why, files, test. Update `guide/how-to-use.md` when a command or the flow changed.

| A change of | Also look at |
|---|---|
| Stage, status, risk or verdict words, columns of the task table, the line of a wave | `kb/plan.template.md`, `.claude/scripts/plan.py` and `lane.py` with `test_lane.py`, the build skill, the agents |
| An agent's name, model or verdict words | the build skill, `CLAUDE.md`, `guide/how-to-use.md` |
| Git or permission rules | `CLAUDE.md` §Git and §Limits, `.claude/settings.json`, `.claude/hooks/commit_check.py` with its tests, `.claude/scripts/lane.py` (it asks the commit check itself), the build skill |

Never weaken a guardrail (force push, secrets, identity, deploy only by the user) unless the user says so explicitly in this session.
