# Upgrade notes: what this branch changes against `main`

For the person who reviews this branch and decides what to merge. `main` is the first variant of the skeleton: one developer, a customer, no tracker, direct commits after the accept. This branch is that skeleton after one week on a second project: an engineer who joins an existing team with Jira, pull requests, four repositories and a wide set of rights. The dated history with the reason, the files and the test of every change is `.claude/CHANGELOG.md`; the reasons in one line each are `guide/lessons.md`; what was left open on purpose is `guide/open-points.md`.

The branch is not a superset of `main`. It replaces the customer by a team, the local task list by the tracker and the direct commit by a pull request. Merging it whole turns `main` into this variant. The blocks below say what can be taken alone.

## How the project values were removed

- Values that are only text became placeholders in the style of `main` (`{{DEVELOPER_NAME}}`, `{{BOARD_ID}}`, `{{WORKING_FOLDER}}` and the rest). `setup_check.py` reports every one that is left.
- Values that code and tests depend on became example names, so that the tests still run: the tracker key `PROJ` (a second key `OPS` in the commit subject pattern), the GitHub organisation `Acme`, the repositories `acme-orchestrator`, `acme-voice-gw`, `acme-backend`, `acme-infra` with the short names `orchestrator`, `voice-gw`, `backend`, `infra`, the site `acme.atlassian.net`, three connector IDs made of repeated digits.
- Names of the team's own scripts, skills, make targets and its review workflow that carried a product or project word were replaced by neutral ones of the same shape (`code_review_bot.yml`, `db-bridge`, `voice-call-suite`, `test_live_call` and others). Names that are generic on their own (`run-unit-tests`, `pr-create`, `update_ecs_service`, `smoke_call`, `make test_unit`) stayed as they were. Both kinds stand in the guard, its tests and the settings as examples of what a team's deploy and publish paths look like; yours will differ, and the lists are the first thing to rewrite.
- The knowledge base is empty: every file keeps its header, its rules and its table heads, no rows. The files whose prose was all project fact (`overview`, `architecture`, `environments`, `process`, `voice`, `people`, `glossary`, `comms/*`, `repos/README`) keep only their headings and table heads.
- `kb/repos/team-skills.md` holds about twenty example rows in place of the about 65 of the project. The guard's tests read some of them.
- People are gone from every example. The developer is "the developer", without a gender.
- The technology stayed named, because the stack knowledge is written for it: LiveKit, AWS, Terraform, Jenkins, Jira, Confluence, Slack, Microsoft 365. So did the kind of product (a phone channel with realtime voice agents), which the reviewer's checklist and the debugging families describe. Other vendors are not named.
- In the changelog, IDs such as `D-019`, `F-05` or `A-04` point to the decision log, the audit reports and the action list of the project. Those files are not part of this repository; the sentence around each ID says what it was about.

## Changes made for the export only

These differ from the folder the branch was taken from, and were made so that a fresh clone passes its own checks.

| File | Change |
|---|---|
| `.claude/hooks/test_guard_recheck.py` | The scope cases name the folder by where it really lies instead of a fixed path; two cases that walk a real clone are added only when the clone exists |
| `.claude/hooks/test_guard.py` | Skill cases use the example rows of the skills table |
| `.claude/scripts/sync_clone_settings.py` | `clones()` returns nothing when `product/` does not exist yet, instead of failing |
| `.gitignore` | The secret patterns of this variant plus the `.gitkeep` exceptions of `main` |
| `README.md`, this file, the status table in `guide/adapting.md` | Written for the export |

## The blocks

Each block names what it is, the files, and what it needs from the other blocks.

### 1. The guard hook and its tests

A `PreToolUse` hook that reads every tool call and answers deny, ask, allow or nothing. It parses shell lines (chains, pipes, substitutions, wrappers, `xargs`, inline code of interpreters, here-documents) and refuses what it cannot read. It knows git and `gh` (protected branches, force-push, identity, commit and pull request texts), the cloud command lines (reads pass, writes are refused), connector tools by the verb in their name, the built-in browser, secrets files, and the roles of the agents (the reviewer cannot edit code, no agent publishes).

- Files: `.claude/hooks/guard.py`, `test_guard.py`, `test_guard_recheck.py`, `.claude/scripts/install_guard.py`, `.claude/scripts/sync_clone_settings.py`, the `hooks`, `deny`, `ask` and `allow` parts of `.claude/settings.json`, `CLAUDE.md` §Hard limits and §Permissions, `guide/cheat-sheet.md` §Guardrails.
- Way of working: a change is made in a copy outside `.claude/hooks/`; the failing cases go into the test table first; `install_guard.py` runs the table against the copy and keeps the previous guard as `local/guard.last-good.py`. A broken guard blocks every session that touches the folder.
- Needs: nothing of the other blocks to run, but its rules assume their layout: team clones in `product/`, task worktrees in `product/task-worktrees/`, outgoing texts in `outbox/<ticket key>/` approved in the task card (block 3), the tracker key in branch names and commit subjects (block 2), the verdict table of team skills (block 4). Taken alone into `main`, the parts about worktrees, approvals and team skills must be cut or `main` must grow the same layout.
- Limits: it reads text and is not a sandbox. `CLAUDE.md` §Hard limits and `guide/open-points.md` say where it ends.

### 2. The tracker owns the task list

Jira is the register of tasks; the ticket key replaces `T-NNN`. `kb/delivery-plan.md` stays as a local mirror that adds what the tracker does not hold: the order of work, dependencies, what a ticket waits for, and a table of other people's tickets a task depends on. Claude never writes to the tracker: at each status change the skill names the move and the developer makes it.

- Files: `.claude/skills/jira-intake/SKILL.md` (new), `CLAUDE.md` §Jira, `kb/delivery-plan.md`, `kb/tasks/_template.md` (the `## Ticket` section and the tracker header fields), `.claude/scripts/kb_lint.py` (`TASK_KEY`, the plan checks), `.claude/rules/kb-conventions.md`, the first step of `task`, `daily-prep` and `checkup`.
- Needs: a read-only connector for the tracker. Independent of blocks 1 and 3.

### 3. Branches, pull requests, review rounds

One branch and one git worktree per task and repository; the clone stays clean on its base branch. Publishing is a step of the orchestrator in the main session: the docs-keeper drafts every outgoing text as a file in `outbox/<ticket key>/`, the developer approves the exact texts, the approval is written into the card with the fingerprint of every file, and only then the commit, the push and the pull request go out. The pull request opens as a draft and gets the team's review bot and our reviewer before it is marked ready. Remarks of reviewers and a red check go back through coder, reviewer and tester (`/task review`). A new card status `IN-REVIEW`; a task is done when its pull requests are merged.

- Files: `.claude/skills/task/SKILL.md` (rewritten: card header with one writer per field, a table for resuming a card by its status, Steps 3, 7 and 8, the draft round), `CLAUDE.md` §Git, the five agent files, `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Status words.
- Needs: block 1 for the enforcement of the approvals (without the guard the approval is a convention), block 2 for the key in names.
- Decision to take: `main` forbids every AI mark in commits. The reference team asks for a `Co-Authored-By` trailer and a pull request footer, so this variant writes those two and nothing else, and the guard checks the trailer. Take the rule of your own project.

### 4. Several repositories that belong to somebody else

The repositories have their own `CLAUDE.md` or `AGENTS.md`, skills, CI and code owners. They are followed and never edited. The notes on a repository live in the knowledge base, with sections the agents read by name; a helper prints only the sections a role needs. Every skill of a team repository gets a verdict (use, ask, never) in one table that the guard reads.

- Files: `kb/repos/README.md`, `kb/repos/_template.md`, `kb/repos/team-skills.md`, `.claude/scripts/kb_section.py`, the first paragraph of each agent file, `.claude/scripts/setup_check.py` (reports a skill without a row).
- Needs: block 1 for the verdicts to bind. `guide/product-CLAUDE.template.md` of `main` is for a repository you own; it is not used in this variant and is left as it was.

### 5. A team instead of a customer

Wording throughout ("the team", "a teammate" instead of "the customer"; `setup_check.py` reports the old wording). Drafts for colleagues follow a profile per reader and per channel, built from what the developer really sent. A background pass reads Slack and Teams every 30 minutes on working days, writes a digest and shows a banner for urgent items; facts reach the knowledge base only through `/process-meeting inbox`.

- Files: `.claude/rules/writing-style.md` §Text for the team, `kb/comms/` (`style.md`, `channels.md`, `evidence.md`, `people/_template.md`), `kb/sent-messages.md`, `kb/inbox/README.md`, `.claude/agents/inbox-monitor.md`, `.claude/scripts/inbox_monitor.sh` and `inbox-monitor.plist`, the monitor's role in the guard, the allow rules for the read tools of the two connectors, `daily-prep` and `process-meeting`.
- Needs: the communication profiles work alone. The monitor needs the connectors, macOS (launchd) and block 1 for its role (it has no shell and writes in four places only).

### 6. Sprints and estimates that belong to the team

The rule of `main` (dates and estimates only organise the work) is replaced: estimates and sprint dates come from the tracker; facts are reported with their numbers, and a ticket that will not fit its sprint is named plainly; a split or a move is drafted for the developer to raise, never made.

- Files: `.claude/rules/writing-style.md` §Time and scope, `CLAUDE.md` §Always, the planner, `checkup`, `daily-prep`, `demo-prep` (sprint review instead of demo), `worklog` (hours per ticket).

### 7. Stack knowledge for realtime voice code

The reviewer's checklist (what is spoken, turn-taking, telephony, the worker's lifecycle, the Java backend, Terraform), the planner's negative criteria, the proof table of `verification-before-completion`, the trap families of `systematic-debugging`, the topics that switch the coder to the stronger model. The tester runs what can run on the machine and turns the rest into exact manual checks.

- Files: `.claude/agents/reviewer.md`, `planner.md`, `tester.md`, the two skills, `/task` Step 4.
- Take it only for a product of this kind; otherwise it is the example of how the four places are rewritten. The `ui-kit` skill of `main` is removed here (no user interface).

### 8. The knowledge base grew

New files: `people.md`, `glossary.md`, `architecture.md`, `environments.md` (with what Claude may read, and how), `process.md`, `voice.md` (the developer's own area), `repos/`, `comms/`, `inbox/`, `sources/confluence-index.md` (one row per wiki page with the date it was read, so a page that changed later is found), `archive/`. `requirements.md` became standing constraints: what every task must respect whatever its ticket says. The linter and the setup check grew with them.

- Files: `kb/`, `kb/README.md`, `kb/templates.md`, `.claude/rules/kb-conventions.md`, `.claude/scripts/kb_lint.py`, `.claude/scripts/setup_check.py` (new), `checkup` (the Confluence delta check, the mode `confluence`).

### 9. The working folder as a local git repository

A branch `history` without a remote, so that a wrong overwrite of a kb file by an agent can be seen and undone. The guard tells it from a team repository and refuses to publish it. `/worklog` commits at the end of the day.

- Files: `CLAUDE.md` §Git, `.gitignore`, `worklog`, the guard (`own_repo`).
- Note for this repository: the template itself is published here on purpose; the rule is about the working folder a project makes from it.

### 10. Read-only channels to outside systems

Rules for each system the developer can reach: the tracker and the wiki (connector, read tools only), Slack (never send; a draft asks), Microsoft 365 (read tools only), the cloud command line (a list of reads; credentials are never read), LiveKit Cloud (its MCP server: reads pass, writes are refused, nothing of the task goes into its analytics; the built-in browser: a click passes unless its summary names a change).

- Files: the connector and browser parts of the guard, the `deny` list of `settings.json`, `CLAUDE.md` §Hard limits, `kb/environments.md` §What Claude may read.
- Needs: block 1.

## What to check after a merge

1. `python3 -I .claude/hooks/test_guard.py`, `python3 -I .claude/scripts/kb_lint.py`, `python3 -I .claude/scripts/setup_check.py` in the merged tree.
2. `grep -rn "the customer" .claude CLAUDE.md kb` if blocks were mixed: the two variants use different words for the other side.
3. The reference map in `.claude/skills/claude-setup/SKILL.md`: it lists which files follow when one changes, and belongs to the variant it came from.
4. A new session: skills and agents load at session start.
