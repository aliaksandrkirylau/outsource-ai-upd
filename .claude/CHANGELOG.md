# Setup changelog

What changed in this setup and why. Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:`.

### 2026-12-26: the personal variant

Why: small own projects from a spec, without a customer and without a team, need speed and one checkpoint; the solo variant asks twice per task and keeps a knowledge base for a customer. Built from `main` after the fixes of the same day (Windows, receipts, risk levels). Reasons with numbers: `guide/lessons.md`.
Files: everything; from `main` came the commit check, `py.sh`, `checks.py`, `kb_section.py`, `setup_check.py`, `systematic-debugging`, `verification-before-completion`.
Test: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` reports no ERROR; a run of `/build` on a small spec ends with `Stage: finished` and a pushed `main`.

### 2026-12-27: faster runs

Why: a measured trial (`guide/lessons.md`, rows with "trial") took 100 minutes for five small tasks and 75 more for an unfinished deploy; two thirds were waiting for commands. The parts now overlap, and what waits has a limit. Expected for the same project: about 50 minutes with the deploy. That is a calculation, `plan.py times` of the next real run shows the number.
Files: `CLAUDE.md` §Risk (two levels, `small` is gone) and §Time; `.claude/scripts/checks.py` (`limit`, `run --limit`), `.claude/scripts/plan.py` (`set`, `verdict`, `start`, `stop`, `times`; two tasks at once), their tests; `.claude/settings.json` (command timeout of 60 seconds, helper folders); the build and deploy skills; planner, coder, checker; `kb/plan.template.md`; `guide/deploy-template/` new; `guide/`, `README.md`.
What it costs: a mistake in a `normal` task may be found only in the final check.
A plan from before: `small` becomes `normal`, a done `high` task gets the line `- Check: ok` in its section.
Test: `sh .claude/scripts/py.sh .claude/scripts/test_checks.py`; `setup_check.py` without ERROR. The template was run inside a throwaway Docker server: first deploy, update, broken update with lost data, rollback, two runs at once. Not tried: a whole `/build` with the new flow.
