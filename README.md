# outsource-ai-upd: the team variant

A Claude Code setup for one engineer who works inside an existing team: the team's tracker owns the task list, the work goes out as pull requests into the team's repositories, and Claude stays read-only everywhere else. This repository is a ready working folder: clone it, fill the placeholders, clone the team's repositories into `product/`, and work through slash commands. It ships empty: placeholders, no project data.

## Three variants

The repository holds three variants of the setup on three branches. They share the pipeline, the knowledge base model and the checks, and they never merge into each other: pick one.

| Variant | Branch | For |
|---|---|---|
| Solo | `main` | One developer alone on a customer project: no tracker, one product repository, a commit and push straight after the accept, the customer as the other side |
| Team (this one) | `variant/existing-team` | One engineer inside an existing team: a tracker and a wiki that are only read, several team repositories with their own rules, one git worktree per task, pull requests and their review rounds |
| Personal | `variant/personal` | Your own small project from a spec, without a customer: one checkpoint for the whole project, then it is built, checked and pushed without you |

## What this variant assumes

| Condition | Assumed | What depends on it |
|---|---|---|
| Team | One developer in the folder. Other people own the board, the review and the deploys | Every file says "the developer" and "the team". Estimates, sprint dates and scope belong to the team: reported, never changed |
| Tracker and wiki | Jira owns the task list, Confluence holds the team's pages. Both are only read | `jira-intake`, `kb/delivery-plan.md` as a local mirror, the status mapping in `kb/process.md`, the page index in `kb/sources/` |
| Code | Several team repositories on GitHub with their own agent rules, CI and code owners | `kb/repos/`, one branch and one worktree per task and repository, a pull request per repository, review rounds until the merge |
| Rights | The developer may hold more rights than Claude should use | The guard hook, the allow, ask and deny lists, a permission prompt on every command that publishes |
| Rhythm | A daily, sprints with a review, one chat tool. The developer posts everything personally | `/daily-prep`, `/demo-prep`, `/worklog`, the people and tone files of the kb |
| Product | None: the core names no technology | Stack rules are added per project (`guide/examples/`, `guide/stack-packs/`) |
| Language | The developer talks to Claude in their own language; every file is English | `CLAUDE.md` §Always |

Another tracker, wiki, chat tool or host, and everything else that differs: [guide/adapting.md](guide/adapting.md).

## How it works

1. **The knowledge base is written for agents.** One fact lives in one place, every fact cites its source, every item has an ID, status words are exact so that skills can grep them. A linter checks the tables. The developer reads briefings, not the kb.
2. **A task runs without the developer between two checkpoints.** The developer approves the task card, the agents build, the developer accepts the result and the exact texts that will go out. The reviewer never edits code, the tester never trusts the coder's report, only the docs-keeper touches the kb, and no agent publishes.
3. **Claude drafts, the developer decides and sends.** No chat message, no Jira comment, no change of scope happens without the developer. Commit, push and pull request each show the normal permission prompt, and nothing that goes out carries an AI mark.
4. **Part of the limits is enforced.** A hook reads every tool call with the project's values from one configuration file and fails closed. It reads text and is no sandbox.

```mermaid
flowchart TD
    A[jira-intake: tickets into kb/delivery-plan.md] --> B[planner writes the task card]
    B --> C{Checkpoint 1: the developer approves the card}
    C -- corrections --> B
    C -- approved --> W[one branch and one worktree per repository]
    W --> D[coder implements, with unit tests]
    D --> F[reviewer attacks the change, tester proves the criteria: at the same time]
    F -- RETURN or DEFECT, at most 2 rounds --> D
    F -- PASS or MANUAL --> G[docs-keeper: kb and the outgoing texts]
    G --> H{Checkpoint 2: the developer accepts the result and the texts}
    H -- remarks --> D
    H -- accept --> I[commit, push, pull request: each with its permission prompt]
    I --> K[review and CI: /task review]
    K -- remarks or a red check --> D
    K -- every pull request merged --> L[card DONE]
```

The commands of a day and the full reference: [guide/cheat-sheet.md](guide/cheat-sheet.md).

## What is in the box

```
CLAUDE.md                     project map, hard limits, git rules; the §Project table holds the project values
.claude/
  settings.json               allow, ask and deny lists, the hook wiring
  hooks/                      guard.py (the guard), guard_config.json (every project value),
                              powershell.py (reads PowerShell and cmd for the guard),
                              modules/ (cloud, shell_deep: off until listed), test_guard.py
  rules/                      writing-style.md (always), kb-conventions.md (in kb/)
  agents/                     planner, coder, reviewer, tester, docs-keeper
  skills/                     task, jira-intake, checkup, daily-prep, process-meeting, worklog, demo-prep,
                              claude-setup, verification-before-completion, systematic-debugging, ui-kit (optional template)
  scripts/                    py.sh (starts every script with a Python that works), checks.py (receipts of the
                              full checks), kb_lint.py, kb_section.py, setup_check.py, sync_clone_settings.py
                              (the limits for a session started inside a clone), clock.py (minutes per step)
  CHANGELOG.md                the history of setup changes
kb/                           empty knowledge base: router, tables, templates
docs/                         documents as received (content never edited)
outbox/                       texts that go out, one folder per ticket
local/                        local-only helper files
product/<repo>/               (you add them) the team's repositories; their own rules win
product/task-worktrees/       one git worktree per task and repository, made by /task
guide/                        cheat sheet, adaptation guide, lessons, examples, stack packs
```

## Start

1. Take this variant's branch, not `main`: `git clone -b variant/existing-team <url of this repository> <working folder>`, then remove its `.git` (or start the optional local history: [guide/adapting.md](guide/adapting.md)).
2. Fill the values, in an editor: every `{{...}}` in `CLAUDE.md` and in `.claude/hooks/guard_config.json` (`sh .claude/scripts/py.sh .claude/scripts/setup_check.py` lists them), then delete the template comment at the top of `CLAUDE.md` and check the default lists of `guard_config.json` (`protected_branches`, `team_files`, `task_branch`: [guide/adapting.md](guide/adapting.md) §First setup, step 2). A value you do not know yet: write `unknown` and have it logged as a question in the first session; never a guess.
3. By hand, in your own terminal, per team repository: `git clone <url> product/<repo>`, then set its repo-local identity to the §Project values (`git -C product/<repo> config user.name "<name>"`, the same for `user.email`). Then `sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py`. The settings and the guard refuse identity and remote changes to Claude on purpose.
4. Run `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` until it shows no `ERROR` line (a `WARN` for the optional `ui-kit` skill may stay). It checks the placeholders, the template comment, the hook wiring, the identity and the settings of every clone, the names of the agents, LF line ends of the scripts, a working Python, and the kb lint. Then start a session in the folder and ask which project agents it sees: planner, coder, reviewer, tester and docs-keeper must be named. If not, restart Claude Code in this folder.
5. Go on with [guide/adapting.md](guide/adapting.md) §First setup from step 5 (the repository map and notes, the first fill of the kb, your sent messages), then type `/task` in a new session.

Checks at any time:

```
sh .claude/scripts/py.sh .claude/scripts/kb_lint.py        # kb lint: clean
sh .claude/scripts/py.sh .claude/scripts/setup_check.py
sh .claude/scripts/py.sh .claude/hooks/test_guard.py
```

## Examples and stack packs

Nothing in these two folders is loaded by a session; they are material for adapting the setup.

| Folder | What |
|---|---|
| [guide/examples/voice-project/](guide/examples/voice-project/README.md) | One filled-in setup as a worked example: a realtime voice product built by a team on a cloud stack. Knowledge base files, the stack rules added to agents and skills, the guard's cloud module and settings |
| `guide/stack-packs/python-backend/` | Ready conventions, review points and proof rules for a Python backend |

Why each rule exists: [guide/lessons.md](guide/lessons.md). Changes to the setup go through `/claude-setup` in a session of their own.
