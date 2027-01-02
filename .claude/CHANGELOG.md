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

### 2026-12-27: waves, four lanes, one script for the routine

Why: the trial plan was a chain, so 50 of its 54 coding minutes lay one behind the other and a second lane would have saved 4. Now the first task builds the skeleton and the boundaries between the modules (`## Boundaries` of the plan), every other task rests on them, and up to four are built at once in working copies of their own. Each merged wave is checked once as a whole beside the next one; only the check of the skeleton is waited for. The full checks run once per wave on the merged code (five runs in a project of 12 tasks and 4 waves, one more per round of fixes), a coder runs the tests of its module. Deploy files and README are a lane of their own beside the waves. Expected by calculation, not measured: 12 tasks in 1.5 to 2.5 hours, 5 small ones in 35 to 45 minutes.
Files: `.claude/scripts/lane.py` new (`open`, `brief`, `land`, `close`, `verdict`, `drop`, `status`) with `test_lane.py`; `plan.py` (`TOGETHER = 4`, `waves`, a chain of more than 4 waves is an error without `- Long chain:`, the verdict belongs to a wave, the task line `- Check:` is gone); `.claude/hooks/commit_check.py` (two-digit task IDs, see below); the build skill (Phase 2 and 3, Continue, Briefs; §Publish is gone); planner, coder, checker; `CLAUDE.md` §Balance, §Risk, §Git; `kb/plan.template.md` (Boundaries, Waves); `guide/product-CLAUDE.template.md` (rows `Install` and `Full checks`, read by `lane.py`); the deploy skill (the proof in two parts); `README.md`, `guide/`.
Found on the way: the commit check let `T-03` pass in a commit message of the product, because its pattern came from the solo variant with three-digit IDs. Fixed, with a test.
What it costs: the usage limit is spent faster and the machine is busier; a mistake in the skeleton or in a boundary costs every task behind it; mistakes at the seams show when the lanes are merged; fewer tests; a mistake is found one wave later.
Not changed: `.claude/settings.json`. `lane.py` is not on its allow list, as `checks.py run` never was: the Auto mode decides each call. A run that stops at such a call needs one more line there, `Bash(sh .claude/scripts/py.sh .claude/scripts/lane.py *)`, which only the user adds.
A plan from before: add `## Boundaries` and `T-01` under Depends on of every later task; the lines `- Check:` are no longer read.
Test: `sh .claude/scripts/py.sh .claude/scripts/test_lane.py` (the script refuses a commit with an AI mark, an internal ID, a secrets file or a key, and a push when the check says no; a conflict stays in its lane; only `main` reaches the remote), `test_checks.py`, `.claude/hooks/test_commit_check.py`, `setup_check.py` without ERROR. Not tried: a whole `/build` with this flow, the lanes with real agents, the Auto mode with `lane.py`.

### 2027-01-02: smaller context for the agents, a new coder after a return

Why: no agent had a limit of its own, so each could grow to the default compaction at about 367K tokens. In the logs of another project with similar roles the testers and coders had a median peak of about 358K. The build skill also left open whether the points of a returned wave go to the coder that built it. 200000 is a starting value, not a measured optimum. The same change stands in `main`.
Files: planner, coder, checker (`autoCompactWindow: 200000`), coder (the brief `fix-N`), the build skill (Phase 2 step 5, Phase 3 step 2, §Briefs), `guide/how-to-use.md`. No script changed.
Test: `setup_check.py`. In the next `/build` a returned wave launches a new coder in `fix-N`. A compaction in an agent's log (`compactMetadata`, `preTokens`) stands below 200000.

### 2027-01-02: every feature of the spec is accounted for

Why: after the "go" nobody looks at the plan again, and the only comparison of the spec with the tasks was one the planner made silently. The idea comes from Spec Kit (`/speckit.analyze`: requirements without a task and tasks without a requirement; `/speckit.converge`: the finished code against the spec). Now the plan holds a table, feature by feature, a script refuses a gap, and the walk-through puts a word on every row. From the same place (its priorities P1 to P3): the tasks of the main scenario stand first, so an interrupted run leaves something that works.
Files: `kb/plan.template.md` (§Coverage in place of §Not built), `.claude/scripts/plan.py` and `test_lane.py`, planner, checker (walk-through), the build skill (checkpoint, Phase 3, final report, Change), `README.md`, `guide/how-to-use.md`.
What it costs: one table for the planner. No agent, no wave and no round more.
A plan from before: add `## Coverage` with its rows; what stood under `## Not built` becomes `not built: <reason>`. Until then `plan.py check` and `plan.py status` report it as an error; `lane.py` goes on.
Test: `sh .claude/scripts/py.sh .claude/scripts/test_lane.py`. Not tried: a whole `/build` with the table.
