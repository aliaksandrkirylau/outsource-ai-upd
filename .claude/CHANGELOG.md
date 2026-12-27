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

### 2026-12-27: the product runs here with its own settings, and every task waits for the user's approval

Why: the owner corrected the first draft of this variant on three points. The flow has to work inside the project as they do: start it with its own settings, run end-to-end tests, use the browser and Telegram, and ask only where something sensitive is touched. After every task they want a report (what was done, what was tested automatically, what is left to try by hand) and nothing committed or pushed before their yes. And every commit carries only their own name.

What changed:
- `CLAUDE.md`: §A live project is replaced by §The project runs here (the settings files stand in `product/` and are loaded by the programs; the list Ask first: a live database, real money, real people, a bulk change in an outside service, a second copy of a live bot; permissions are settled once and written into the card) and §The checkpoint. §Git: commit and push only after the approval, the user's identity as it is.
- The card (`kb/project.template.md`): the sections Running it here, Live and test, Permissions; a row for the project's own end-to-end tests.
- `lane.py`: a task goes `todo`, `in-progress`, `waiting`, `done`. New: `report` (full checks, the print of the change, `waiting`), `approve <name> -- "<the user's words>"`, `show`. `land` no longer takes `--quick`; it refuses a task without a recorded approval and a task whose change is not the one that was reported. A task that waits is put aside in a stash named `lane waiting <name>` when another one starts, and comes back for `start`, `show` and `land`; a change that no longer fits is left with conflict marks, exit code 3. A settings file in `product/` no longer stops a start.
- `commit_check.py`: a commit or a push in `product/` that is typed as a command is refused; `lane.py` passes because it names itself in the event it hands to the check.
- `/connect`: the name and email of the commits are shown; the talk settles the settings files, live and test, the test bot, account and database, Telegram Web and the permissions; then the first start of the product. `/task`: the scenarios, the end-to-end pass by the orchestrator (browser, Telegram, API, data), the report in a fixed form, the stop, the user's answer. `scout`, `coder`, `checker`, the deploy skill, `facts.py` (settings files in the folder are named, and those the project does not ignore), `README.md`, `guide/`.
- `.claude/settings.json`, `allow` only: the lines for staging, committing, worktrees and cherry-picks in `product/`, for staging and committing in `local/work/*`, the two pushes to `main`, `plan.py` and `kb_section.py` are gone. Nothing was added. `deny` is unchanged: the settings files stay closed for reading as text, and removing those lines is the user's own edit.

What it costs: about ten minutes of an end-to-end pass per task, and a session with a browser; a stop after every task; two waiting tasks that change the same lines need one more round when the second is committed. The approval is recorded by the orchestrator with the user's words: the script cannot see the chat, so that this happens only on a real message of the user is a rule, held by the journal the user can read, not by a lock.

Still in the branch without a use: the seven files of the earlier flow that the entry above lists. Deleting them was stopped twice by the Auto mode and waits for the user.

Files: `CLAUDE.md`, `.claude/scripts/lane.py`, `test_lane.py`, `facts.py`, `test_facts.py`, `.claude/hooks/commit_check.py`, `.claude/settings.json`, `.claude/agents/`, `.claude/skills/connect/`, `task/`, `deploy/`, `claude-setup/`, `kb/project.template.md`, `README.md`, `guide/how-to-use.md`, `guide/lessons.md`.

Test: `test_lane.py`, 13 tests: `land` before a report, without an approval, with an approval of an older report and with code changed after the report commits nothing; an approval without the user's words is refused; two tasks wait side by side and are committed each on its own; a change that waited and no longer fits; a commit and a push typed in `product/` are refused by the hook; a settings file the project ignores neither stops a start nor is committed or printed. `test_facts.py`, `test_checks.py`, `test_commit_check.py`, `setup_check.py`. Not tried: `/connect` and `/task` with real agents, the end-to-end pass in a browser and in Telegram, the Auto mode with `lane.py`.

### 2026-12-27: the files of the earlier flow are removed

Why: nothing of this variant reads them, and the user allowed the deletion that the two entries above left open.

Files: removed: `.claude/skills/build/`, `.claude/agents/planner.md`, `.claude/scripts/plan.py`, `.claude/scripts/kb_section.py`, `kb/plan.template.md`, `guide/product-CLAUDE.template.md`, `docs/.gitkeep`.

Test: the script tests and `setup_check.py`, run again after the removal.
