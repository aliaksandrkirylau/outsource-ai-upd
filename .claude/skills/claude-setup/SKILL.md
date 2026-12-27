---
name: claude-setup
description: >-
  Setup mode: fixes or changes this Claude Code setup itself (CLAUDE.md, agents, skills,
  settings, hooks, scripts), never the connected project. Started only by typing /claude-setup.
argument-hint: "[problem seen | change wanted]"
disable-model-invocation: true
---

# /claude-setup: work on the setup, not on the project

Request: `$ARGUMENTS`. Empty: ask in one line what to fix or change. This session touches neither `product/` nor the filled files of `kb/` (`project.md`, `map.md`, `tasks.md`).

1. **Understand.** What was expected, what happened, at which step. Evidence missing: ask for it, never fix from a guess.
2. **Cause.** Name the instruction, script or setting that produced it, with `file:line`, or the one that is missing. Grep the setup for every name the change touches.
3. **Propose** in the user's language: the cause, the change per file, what else must follow, what could break. A mechanical check (a permission rule, the commit check, `lane.py`, `setup_check.py`) is better than one more sentence. A Claude Code feature you are not sure of: look it up at code.claude.com/docs. Wait for the yes.
4. **Apply** in the style of the file: short, English, no em or en dash.
5. **Verify**: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; after a change to a script or hook, its tests; what only a real task shows: the exact command to try.
6. **Record** in `.claude/CHANGELOG.md`: what, why, files, test. Update `guide/how-to-use.md` when a command or the flow changed, and add a row to `guide/lessons.md` when the change comes from a real problem.

| A change of | Also look at |
|---|---|
| A line of the card that a script reads (`Branch`, `Push`, `Branch prefix`, `Confirmed`, the row `Full checks`), the status or risk words, the columns of the journal, the lines `Reported` and `Approved` of a task | `kb/project.template.md`, `.claude/scripts/lane.py` with `test_lane.py`, `setup_check.py`, the connect and task skills, the agents |
| An agent's name, model or verdict words | the connect and task skills, `CLAUDE.md`, `guide/how-to-use.md` |
| Git or permission rules | `CLAUDE.md` §Git and §Limits, `.claude/settings.json`, `.claude/hooks/commit_check.py` with its tests, `.claude/scripts/lane.py` (it asks the commit check itself) |
| What the facts script collects | `.claude/scripts/facts.py` with `test_facts.py`, the scout |

Never weaken a guardrail (force push, secrets never shown, identity, the list Ask first, no commit before the user's approval, deploy only by the user) unless the user says so explicitly in this session.
