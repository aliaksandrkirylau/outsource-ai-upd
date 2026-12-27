# Setup changelog

What changed in this setup and why. Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:`. The history before this variant is in the branch `variant/personal`.

### 2026-12-27: the variant for a personal project that already exists

Why: the personal variant builds a product from nothing in one run. Small own projects that already run (bots of 4000 to 5000 lines, sites, backend services) need the opposite: the project is studied once, then small changes go through a short path, one at a time, without loading the machine and without long test runs. Reasons with numbers: `guide/lessons.md`.

What it is: a wrapper folder around a clone in `product/`. `/connect` clones, a script collects the facts, the `scout` writes the project card and the map and runs the project's checks where that is safe, the user confirms the rules once. `/task` takes a sentence: one `coder` in `product/`, the touched tests, a look at the diff, the `checker` only for risky changes, then `lane.py land` runs the full checks once, commits in the project's style and pushes by the rule of the card (`working`, `none` or `separate`).

Files: new: `.claude/skills/connect/`, `.claude/skills/task/`, `.claude/agents/scout.md`, `.claude/scripts/facts.py` with `test_facts.py`, `kb/project.template.md`, `kb/map.template.md`. Written again: `CLAUDE.md` (with §A live project), `.claude/scripts/lane.py` (`status`, `add`, `start`, `brief`, `check`, `land`, `push`, `drop`, `times`; the journal `kb/tasks.md`; the branch and the push rule come from the card) with `test_lane.py`, `coder` and `checker`, the deploy skill, `/claude-setup`, `setup_check.py` (the card instead of the plan), `README.md`, `guide/`. Unchanged: the commit check with its tests, `checks.py` with its tests, `py.sh`, `guide/deploy-template/`, `guide/server-info.sh`, the two skills for debugging and for verification.

Gone with the flow they served: working copies per task, checks of merged groups of tasks, the final check from a clean clone. Their files have no use any more and are still in the branch, because deleting them needs the user's yes: `.claude/skills/build/`, `.claude/agents/planner.md`, `.claude/scripts/plan.py`, `.claude/scripts/kb_section.py`, `kb/plan.template.md`, `guide/product-CLAUDE.template.md`, `docs/.gitkeep`. Nothing of the new flow reads them.

Not changed: `.claude/settings.json`. Its allow list still names `plan.py`, `kb_section.py`, worktrees of `product/` and a push to `main`; these lines have no use any more and only the user removes them. `lane.py` and `facts.py` are not on the list: the Auto mode decides each call.

Guardrails that are new: the project always comes as a fresh clone; a `.env` in the clone or a tree that is not clean stops the start of a task; nothing is started with real settings; `lane.py` never merges or rebases what went apart and pushes only the branch the rule names; a dropped task is kept in a stash.

What it costs: tasks given together are done in a row; a tiny change is not reviewed; a usual change gets one look, by the orchestrator; a break far from the change can pass when the full checks are not in the card.

Test: `sh .claude/scripts/py.sh .claude/scripts/test_lane.py` (a task from its start to the pushed branch `master`; the script refuses a commit with an AI mark, a secrets file, a key or a file of this folder, and a push when the check says no; the three push rules; a start that touches nothing it did not make; a branch that went apart; a drop into a stash; red full checks), `test_facts.py` (the facts of a small project; no value of a setting is printed), `test_checks.py`, `.claude/hooks/test_commit_check.py`, `setup_check.py` without ERROR. `facts.py` was run once on a clone of a real bot of 6000 lines: 2 seconds. Not tried: `/connect` and `/task` with real agents, the scout's ten to fifteen minutes, the Auto mode with `lane.py`.
