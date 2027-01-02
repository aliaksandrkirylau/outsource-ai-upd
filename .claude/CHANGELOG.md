# Claude Code setup changelog

Purpose: what changed in the Claude Code setup (CLAUDE.md, agents, skills, rules, hooks, settings, kb structure rules) and why, so a setup session knows the history.
Written by: `/claude-setup`. Last updated: 2027-01-02.

Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:` (how it was or should be checked).

### 2026-11-30: template baseline

Why: the setup starts from the existing-team variant of the template: one engineer inside a team with Jira, Confluence, several repositories and pull requests. The tracker, the wiki and the chat are read-only.
A task runs in its own worktree and goes out as a pull request after the developer accepted the result and saw the exact outgoing texts; every publishing command shows the permission prompt. Why each rule exists: `guide/lessons.md`.
A gap the code must handle that no source covers is a criterion marked `(assumed)` whose question is logged once the card is approved; a remark that changes a criterion rewrites it in the card. Worklog bullets of a task are written when its pull requests open and when they merge; hours stay with `/worklog`. The start steps put the by-hand part first (values, clones, repo-local identity, clone settings), then the setup check, which also reports the template comment of `CLAUDE.md` and agent skills that do not exist.
Files: `CLAUDE.md`, `.claude/settings.json`, `.claude/hooks/`, `.claude/rules/`, `.claude/agents/`, `.claude/skills/`, `.claude/scripts/`, `kb/` skeleton, `guide/`.
Test: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on the empty skeleton; `python3 -I .claude/hooks/test_guard.py` passes; after the start steps of `README.md`, `python3 -I .claude/scripts/setup_check.py` shows no ERROR. In a new session `/checkup quick` gives a status and changes no file.

### 2026-12-26: works on Windows, effort follows risk

Why: an audit of a real build with an older edition (five tasks, 171 minutes of agent work) and a check of this edition. On Windows the guard blocked every guarded call (`python3` is a store stub, exit 49), the scripts misread UTF-8, and path rules met backslashes. In the pipeline: every task took every role one after another, the tester repeated what tests already proved, small notes started full rounds, the reviewer was not told to attack, nobody checked a card before the code. Reasons with numbers: `guide/lessons.md`.
Files: `.claude/scripts/` (`py.sh` and `checks.py` new; UTF-8 and paths in all), `.claude/hooks/`, `.claude/settings.json`, `.gitattributes`; `.claude/rules/kb-conventions.md` §Risk and proof levels; the card template (`Risk:`, `check:`); planner, coder, reviewer, tester; the task skill with `publish.md` and the new `briefs.md`; `verification-before-completion`; `guide/`, `README.md`.
Existing cards: a card without `Risk:` is `normal`, a criterion without `check:` is `run`; nothing has to be migrated. After the update run `sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py`: the clones hold the old hook wiring.
Test: `sh .claude/scripts/py.sh .claude/hooks/test_guard.py` passes; `setup_check.py` on the unfilled template reports only placeholders and the `TEMPLATE` comment. In a new session `/task` on a small ticket launches coder and reviewer only; on a normal one reviewer and tester start in one message.

### 2026-12-27: time limits and a clock

Why: a measured run of the personal variant showed that two thirds of the time went into waiting for commands, 36 minutes of it for two that hung (`guide/lessons.md`, last row). The roles and both checkpoints stay as they are.
Files: `.claude/scripts/checks.py` (`limit`, `run --limit`) with its tests, `.claude/scripts/clock.py` new, `.claude/settings.json` (command timeout of 60 seconds), `CLAUDE.md` §Always, coder, reviewer, tester, the task skill (Step 4), `guide/lessons.md`.
Test: `sh .claude/scripts/py.sh .claude/scripts/test_checks.py` passes; `sh .claude/scripts/py.sh .claude/scripts/clock.py start "x"`, then `stop "x"`, then `show`. In a new session `/task` names the minutes at checkpoint 2.

### 2027-01-02: smaller context for the agents, a new coder after a return

Why: no agent had a limit of its own, so each could grow to the default compaction at about 367K tokens. In the logs of another project with similar roles the testers and coders had a median peak of about 358K. The coder also kept the context of the round that failed. 200000 is a starting value, not a measured optimum. The same change stands in `main`.
Files: the five agents (`autoCompactWindow: 200000`), coder (a later round reads the Implementation report too), the task skill (Step 4) and its `briefs.md`, `guide/cheat-sheet.md`, `guide/adapting.md`. Existing cards: nothing to migrate.
Test: in a new session `/task` on a normal ticket; after a `RETURN` a new coder is launched, not messaged. A compaction in an agent's log (`compactMetadata`, `preTokens`) stands below 200000.

### 2027-01-02: contracts and deviations are visible in the card

Why: two ideas taken from Spec Kit after a comparison with it. A task that broke a rule of the team showed it first in the pull request, where it costs a review round. And a card with two repositories named the order of the merges but not what the two sides say to each other before, after and between them.
Files: `kb/tasks/_template.md` (§Contracts, §Deviations from the team's rules; both only when they apply), planner (two rules, the digest), reviewer (card review, points 6 and 11), the task skill (Step 3), docs-keeper (pull request body), `guide/cheat-sheet.md`, `guide/lessons.md`.
Existing cards: a card without the two sections has neither; nothing to migrate. A card in work whose change breaks a rule gets the row through a revision by the planner.
What it costs: a few lines in the cards that need them, nothing in the others. No agent and no round more.
Test: `setup_check.py` and `kb_lint.py` as before. In a new session `/task` on a ticket that changes an endpoint another repository reads: the digest at checkpoint 1 shows before and after. Not tried yet on a real ticket.
