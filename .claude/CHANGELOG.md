# Claude Code setup changelog

Purpose: what changed in the Claude Code setup (CLAUDE.md, agents, skills, rules, hooks, scripts, settings, kb structure rules) and why, so a setup session knows the history.
Written by: `/claude-setup`. Last updated: 2027-01-02.

Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:` (how it was or should be checked).

### 2026-11-30: template baseline

Why: the setup starts from the outsource-ai-upd template: one developer, no tracker, time and materials, two checkpoints per task, commit and push after the developer's accept. A task card has one writer per field and is resumed at its status in any session. A case no source covers is an `(assumed)` criterion whose question is logged at approval; a remark at checkpoint 2 rewrites the criterion it changes; the day report's line for a task is written after the accept, and only `/worklog` sets the hours. The product repository is set up by the developer by hand (`README.md` §Start a project). Why each rule exists: `guide/lessons.md`.
Files: `CLAUDE.md`, `.claude/settings.json`, `.claude/rules/`, `.claude/agents/`, `.claude/skills/`, `.claude/hooks/` (`commit_check.py` and its tests), `.claude/scripts/` (`kb_lint.py`, `kb_section.py`, `setup_check.py`), `kb/` skeleton, `guide/`.
Test: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on the empty skeleton (it also checks plan cells and assumed criteria); `python3 -I .claude/scripts/setup_check.py` on the unfilled template reports only the placeholders and `TEMPLATE` comments; `python3 -I .claude/hooks/test_commit_check.py` passes. In a new session `/checkup quick` gives a status and changes no file.

### 2026-12-26: works on Windows, effort follows risk

Why: an audit of a real build with an older edition (five tasks, 171 minutes of agent work) and a check of this edition. On Windows the commit check was silently off (`python3` is a store stub, exit 49; a hook blocks only with 2), the scripts misread UTF-8 and path lists never matched. In the pipeline: every task took every role one after another, the tester repeated what tests already proved, small notes started full rounds, the reviewer was not told to attack, nobody checked a card before the code. Reasons with numbers: `guide/lessons.md`.
Files: `.claude/scripts/` (`py.sh` and `checks.py` new; UTF-8 and paths in all), `.claude/hooks/`, `.claude/settings.json` (hook wiring), `.gitattributes`; `.claude/rules/kb-conventions.md` §Risk and proof levels; the card template (`Risk:`, `check:`); planner, coder, reviewer, tester, docs-keeper; the task skill and its new `briefs.md`; `verification-before-completion`; `guide/`, `README.md`.
Existing cards: a card without `Risk:` is `normal`, a criterion without `check:` is `run`; nothing has to be migrated. Delete nothing from a card in work; its next round follows the new flow.
Test: `sh .claude/scripts/py.sh .claude/hooks/test_commit_check.py` and `.claude/scripts/test_checks.py` pass; `setup_check.py` on the unfilled template reports only placeholders and `TEMPLATE` comments. In a new session `/task` on a small task launches coder and reviewer only; on a normal one reviewer and tester start in one message.

### 2026-12-27: time limits and a clock

Why: a measured run of the personal variant showed that two thirds of the time went into waiting for commands, 36 minutes of it for two that hung (`guide/lessons.md`, last row). The roles and both checkpoints stay as they are.
Files: `.claude/scripts/checks.py` (`limit`, `run --limit`) with its tests, `.claude/scripts/clock.py` new, `.claude/settings.json` (command timeout of 60 seconds), `CLAUDE.md` §Always, coder, reviewer, tester, the task skill (Step 4), `guide/lessons.md`.
Test: `sh .claude/scripts/py.sh .claude/scripts/test_checks.py` passes; `sh .claude/scripts/py.sh .claude/scripts/clock.py start "x"`, then `stop "x"`, then `show`. In a new session `/task` names the minutes at checkpoint 2.

### 2027-01-02: smaller context for the agents, a new coder after a return

Why: no agent had a limit of its own, so each could grow to the default compaction at about 367K tokens. In the logs of another project with similar roles the testers and coders had a median peak of about 358K. The coder also kept the context of the round that failed. 200000 is a starting value, not a measured optimum.
Files: the five agents (`autoCompactWindow: 200000`), coder (a later round reads the Implementation report too), the task skill (Step 4) and its `briefs.md`, `guide/cheat-sheet.md`, `guide/adapting.md`. Existing cards: nothing to migrate.
Test: in a new session `/task` on a normal task; after a `RETURN` a new coder is launched, not messaged. A compaction in an agent's log (`compactMetadata`, `preTokens`) stands below 200000.

### 2027-01-02: `/checkup requirements`

Why: two gaps found in a comparison with Spec Kit. The requirements were never read as one list before the plan: contradictions between two of them, vague words and undescribed errors came up one task at a time. And a requirement became `done` through the accept of its card, never through a look at the code: what got lost between the requirement and the criteria stayed lost.
Files: `.claude/skills/checkup/SKILL.md` (§Requirements mode, description, argument), process-meeting (one line in the report), `CLAUDE.md` §Workflow, `README.md` (§The day, §Start a project step 9 new), `guide/cheat-sheet.md`, `guide/lessons.md`. Nothing to migrate; no new status word, no new file.
What it costs: nothing in a task. The mode runs when the developer types it.
Test: `setup_check.py` and `kb_lint.py` as before. In a new session `/checkup requirements` on a list with one vague row and two that contradict each other: two questions with proposed answers, no row completed by itself. Not tried yet on a real list.
