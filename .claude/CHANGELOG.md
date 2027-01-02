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

### 2026-12-27: the work happens in the owner's own folder, and one prompt installs the setup into a project

Why: the owner does not want a copy of the project and does not want to move it: the changes have to be made in the folder where the project already stands. And they want no steps by hand: one prepared prompt, pasted in a session of the project, should put the setup there and prepare everything.

What changed:
- `lane.py link <path>`: `product/` becomes a link to the owner's folder (a junction on Windows, a symbolic link elsewhere); `lane.py unlink` takes it away and leaves the folder. `/connect <path>` now links; a clone is made for a link of a repository or for `/connect <path> copy`.
- The setup may stand inside the project, directly in its top folder (`.workflow/`). `lane.py link ..` then makes no link (it would be a loop that tools walking the tree run through): it hides the folder from the project's git with a line in `.git/info/exclude`, writes `local/inside`, and from then on `lane.py`, `checks.py`, `facts.py`, `setup_check.py` and the commit check take the folder around the setup as the project. In the files of the setup `product/` then reads as `../`.
- In the owner's folder the flow never leaves their branch: a start on another branch than the card's stops. The commit check refuses a typed commit there by any path, and a staged file of a setup that stands inside the project.
- `guide/install-prompt.md`: the prompt, nine steps, each with its command, its good result and what to do otherwise. It ends by opening the session for `/connect` (the desktop app), or with three lines for the owner (a terminal).
- `/connect`: asks for access to the owner's folder once, and proves once that the commit check is alive in the session (a dry run of a commit has to be refused).
- `.gitignore`: `/product` instead of `product/`, so that a link is ignored as well.

What it costs: the flow and the owner share one tree: a task starts only on a clean tree and on the branch of the card, and an edit of the owner while a task waits needs a new report. A setup inside the project is hidden from git only: an image built with `COPY . .` carries it unless `.dockerignore` names it, and a linter that skips neither dot folders nor git's exclude file walks through it.

Files: `.claude/scripts/lane.py`, `test_lane.py`, `checks.py`, `facts.py`, `setup_check.py`, `.claude/hooks/commit_check.py`, `.claude/skills/connect/SKILL.md`, `.claude/agents/scout.md`, `CLAUDE.md`, `README.md`, `guide/install-prompt.md`, `guide/how-to-use.md`, `guide/lessons.md`, `.gitignore`.

Test: `test_lane.py`, 15 tests: two new ones, a task from its start to the pushed branch in a linked folder and in a project around the setup; the typed commit refused in both; the owner's branch not left; `unlink` only without open tasks and without touching the folder; a staged file of the setup refused. The steps of the install prompt were run once by hand on a throwaway repository. Not tried: the prompt pasted into a real session, the session it opens, and whether a session opened in `.workflow/` loads the hooks of that folder (this is what the dry run in `/connect` finds out).

### 2026-12-28: a lighter path for a usual task

Why: the owner checked the balance of speed and quality once more. They are the only reader of the code, they try every feature themselves, and a second or third round after their own try is fine. What has to hold is the function the task asked for; a small flaw of the interface is not worth 20 to 30 more minutes of a task. And they want every feature of a site or a bot walked through by hand at the end, always, while tests and answers of the API stay with the coder.

What changed:
- Risk: `high` is only what cannot be taken back: money; sign-in, access or secrets; a migration, or deleting or overwriting in bulk; messages to real people. A fragile place of the map, the deploy files, background work on shared data and what strangers supply are `normal`: the orchestrator's look at the diff goes to that place. "As high" in the task still gives the checker.
- The proof has two parts that do not repeat each other. `by a request` (an API call, a command, a query): the coder, once. `by hand` (the browser, Telegram): the orchestrator's final pass, always for a site or a bot, also when the change sits in the backend. A product without such a face has no pass.
- The pass: five minutes instead of ten, the main path, one round of fixing instead of two, a page read as text where that is enough. A flaw of look, wording or layout fails no scenario: it is a line `Noticed:` of the report.
- The product is started once: the coder leaves it up for the pass and writes how to stop it into `local/running.txt`; the orchestrator checks that it answers, starts it itself when it does not, and stops it at the end. `/task` without words stops what a break left up.
- A tiny task is reported in three lines.

What it costs: a mistake at a fragile place, in a deploy file or in background work is found by one look instead of an attack. A flaw of the interface off the main path reaches the owner. A product left up by the coder runs until the pass ends.

Files: `CLAUDE.md`, `.claude/skills/task/SKILL.md`, `.claude/agents/coder.md`, `.claude/agents/checker.md`, `kb/map.template.md`, `README.md`, `guide/how-to-use.md`, `guide/lessons.md`. No script changed.

Test: `setup_check.py`. Not tried: a task with real agents; whether a product started by the coder is still up when the coder has ended (when it is not, the orchestrator starts it, as before). Expected, not measured: 7 to 10 minutes for a tiny task until the report, 12 to 20 for a usual one, 25 to 35 for a `high` one.

### 2026-12-28: best practice and bounded refactoring, the neighbour scenario, the full walk

Why: the owner asked what the lighter path costs over a long time, and then for four changes. Refactoring must not be forbidden, and a task has to take the best solution by the practice of the stack, not always the simplest. A break far from a change must be caught. And the two corrections proposed with the answer: what strangers supply is risky again, and the whole product is walked from time to time.

What changed:
- The solution: what a good engineer of the project's stack would choose for this project (the right place, what exists reused, the cause fixed, the data modelled properly, the framework used as meant), not the quickest patch and not a construction for a future nobody asked for. A gap in how to build something is filled by the best practice of the stack; a gap in what was asked by the most likely reading.
- Refactoring belongs to a task where the task goes through the code: inside the files of the task, the behaviour unchanged, named in the report (`Refactored:`). A wider one is a finding and a task the owner orders. Still no reformatting of untouched lines; a new dependency only as the standard answer of the stack, named.
- Where the project's own way is a known bad practice, new code does it right and the old place is a finding.
- The orchestrator's look at the diff also asks whether the change is built well; taste is no point.
- Risk: opening or running what strangers supply is `high` again (five signs).
- The neighbour: when the change goes through code another flow shares, the main path of the nearest such flow is one more scenario.
- `/task walk`: every main flow of the map once, by hand and by requests, and the full checks; nothing is changed, a break becomes a task `todo` and a finding. `lane.py walked -- "<what was found>"` writes it into the journal; `status` and `land` remind after ten landed tasks (`WALK_EVERY`).
- The coder's aim: 12 minutes for a usual task, 18 for a `high` one.

What it costs: two to five minutes more per usual task; a walk of ten to twenty minutes per ten tasks; diffs that hold a refactoring beside the change, which the owner reads in the report.

Files: `CLAUDE.md`, `.claude/skills/task/SKILL.md`, `.claude/agents/coder.md`, `.claude/agents/checker.md`, `.claude/scripts/lane.py`, `test_lane.py`, `kb/map.template.md`, `README.md`, `guide/how-to-use.md`, `guide/lessons.md`. New command of a script: `lane.py walked`; `.claude/settings.json` is unchanged.

Test: `test_lane.py`, 16 tests: the new one lands three tasks with the reminder set to two: it comes at the second landing in `land` and `status`, `walked` needs its words and writes one line under Log, and the count starts again. `setup_check.py`. Not tried: a task and a walk with real agents. Expected, not measured: 15 to 25 minutes for a usual task until the report.

### 2026-12-28: the install prompt tells what the flow does now

Why: the prompt described the work after the installation in one line, from before the last two changes of the flow.

What changed, in `guide/install-prompt.md`: above the line, a table of the three things the owner types afterwards (`/task <what to change>`, `/task`, `/task walk`) and what the walk by hand needs (a browser signed in to the test account, Telegram Web for a bot). Step 2: a setup that is already installed is not renewed by the prompt, and the report says so. Step 9: the report tells how a task goes now, which changes get the second agent, the full walk, and what the session needs for the walk by hand. The steps that install (1 to 8) are as they were.

Test: none run: only words for the owner changed, no command of the prompt.

### 2027-01-02: smaller context for the agents, a new coder after a return

Why: no agent had a limit of its own, so each could grow to the default compaction at about 367K tokens. In the logs of another project with similar roles the testers and coders had a median peak of about 358K. The coder also kept the context of the attempt that the checker returned. 200000 is a starting value, not a measured optimum. The same change stands in `main`.

What changed: `autoCompactWindow: 200000` in scout, coder and checker. After a `RETURN` of the checker (a `high` task) a new coder fixes the points. The orchestrator's own point, a failed scenario, red checks the first time and the user's remarks stay with the same coder: these rounds are short.

Files: the three agents, the task skill (§One task step 5, §Briefs), `guide/how-to-use.md`. No script changed. A project that is already connected keeps its old copy of the setup.

Test: `setup_check.py`. In a new session `/task` on a `high` task: after a `RETURN` a new coder is launched, not messaged. A compaction in an agent's log (`compactMetadata`, `preTokens`) stands below 200000.

### 2027-01-02: an agreement before a large task, and bugs seen before they are fixed

Why: two ideas taken from Spec Kit after a comparison with it. Its specification step asks what the result is before any code; here the first thing the user saw of a large task was the finished change. Its bug workflow separates "reproduced and gone" from "should be fixed"; `/task` had no word about bugs, and the report did not say whether the symptom was ever seen.

What changed: a large task (more than about three modules or twenty minutes of a coder) is cut into parts, shown in at most ten lines and started after the user's yes; `lane.py start` refuses a part whose agreement was asked for and not given, `status` marks it. Usual and tiny tasks go as before. A bug carries `- Symptom:`, the coder sees it happen before the first edit, and the report has a line before and after, or says that it was not reproduced.

Files: the task skill (§A large task new; §One task, §Several, §Go on, §The report to the user), `.claude/scripts/lane.py` with its test, coder, `CLAUDE.md` §Always, `README.md`, `guide/how-to-use.md`, `guide/lessons.md`.

Test: `sh .claude/scripts/py.sh .claude/scripts/test_lane.py`. Not tried: a large task and a bug in a connected project.
