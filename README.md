# outsource-ai-upd: the variant for an existing team

A Claude Code setup for one engineer who joins an existing team: the team's tracker owns the task list, work goes out as pull requests into the team's repositories, and a guard hook keeps Claude read-only everywhere the engineer has more rights than a newcomer should use.

This branch is the third iteration of the framework. The `main` branch holds the second one (one developer, a customer, no tracker, direct commits). This one is what `main` became after `guide/adapting.md` was applied on a real project and the result was audited twice and repaired. All project, company and people details are removed; what is left of them are placeholders (`{{...}}`) and example names (the tracker key `PROJ`, the GitHub organisation `Acme`, the repositories `acme-*`).

What changed against `main`, block by block, and which blocks can be taken alone: [guide/upgrade-notes.md](guide/upgrade-notes.md).

## Conditions it was built for

Read this before you use it. Every rule here was shaped by one project. Where yours differs, the setup needs changes; [guide/adapting.md](guide/adapting.md) says which.

| Condition | In the reference project | What depends on it |
|---|---|---|
| Team | One engineer, new in an existing product team. Other people own the board, the review and the deploys | Every file says "the developer" and "the team". Estimates, sprint dates and scope belong to the team: they are reported, never changed |
| Tracker | Jira owns the task list. A task is a ticket assigned to the developer, and its ID is the ticket key | `jira-intake`, `kb/delivery-plan.md` as a local mirror with order and dependencies, the status mapping in `CLAUDE.md` §Jira. Claude never writes to Jira |
| Code | Four existing team repositories with their own agent rules, skills, CI and code owners. One branch and one git worktree per task and repository; a pull request per repository; a draft round with the team's review bot before the pull request is marked ready | `/task` Steps 3, 7 and 8, `kb/repos/`, the verdict table for team skills, the guard |
| Rights | The engineer has admin rights on the repositories and admin roles in the cloud account. Nothing on the server side stops a mistake | The guard hook, the deny and ask lists, the approval of every outgoing text with a fingerprint |
| Outside systems | Jira, Confluence, Slack, Microsoft 365, AWS and LiveKit Cloud are reachable from the machine, and all are read-only for Claude | `CLAUDE.md` §Hard limits, the connector rules of the guard, `kb/environments.md` §What Claude may read |
| Product | Realtime voice agents in Python on LiveKit, a Java backend, Terraform. Agents cannot place a call or deploy | The reviewer's checklist, the planner's negative criteria, the proof table, the `MANUAL` verdict of the tester |
| Rhythm | A daily stand-up, one-week sprints with a review, chat in Slack and Teams. The developer posts everything personally | `/daily-prep`, `/demo-prep`, `/worklog`, the communication profiles in `kb/comms/`, the inbox monitor |
| Language | The developer talks to Claude in their own language; every file is English | `CLAUDE.md` §Always, the writing rules |
| Working folder | A local git repository without a remote, for undo only. The team clones live in `product/` and are not part of it | `CLAUDE.md` §Git, `/worklog` |
| Tooling | Claude Code in the Auto mode with an allow list; Opus plans and reviews, Sonnet codes (Opus for a named list of topics), tests and keeps the kb | Agent frontmatter, the model rule in `/task` Step 4 |

Proven: one week of daily use on one real project. The setup was built in two days, audited by two independent sessions (29 and 39 findings, fixed or listed in [guide/open-points.md](guide/open-points.md)), and then carried two tickets through the pipeline: one to a merged pull request, one through several review rounds of the team (still in review when this was written). The guard's test table holds 1125 cases, most of them forms that got through once.

Not proven: the draft round (added from what those review rounds showed; it has not run live yet), the standard git steps without a prompt (tested in the guard's table and on one real worktree, not through a whole task), a card with two repositories, a second engineer in the same folder, any tracker but Jira, any host but GitHub, and everything this README does not name. This export itself was never run as a fresh project: the checks pass in it, the skills were not started from it.

## How it works

Four ideas carry it. The first three are those of `main`.

1. **The knowledge base is written for agents, not for people.** One fact lives in one place, every fact cites its source, every item has an ID, status words are exact so that skills can grep them. A linter checks the tables. The developer never has to read it: skills turn it into short briefings.
2. **A task runs without the developer between two checkpoints.** The developer approves the task card (scope and testable acceptance criteria), then the agents do the work, then the developer accepts the result and the exact texts that will leave the machine. Roles are separated on purpose: the reviewer never edits code, the tester never trusts the coder's report, only the docs-keeper touches the knowledge base, and no agent publishes.
3. **Claude drafts, the developer decides and sends.** No chat message, no Jira comment, no change of scope happens without the developer. On GitHub Claude sends only texts the developer approved word for word.
4. **The limits are enforced, not only asked.** A hook reads every tool call. It refuses writes to the tracker, the wiki, the chats, the cloud and protected branches, asks before every other git or GitHub write, and lets the standard publishing steps of `/task` pass only when the text is the approved one. It is a filter over text, not a sandbox; `CLAUDE.md` §Hard limits says where it ends.

### The `/task` pipeline

```mermaid
flowchart TD
    A[jira-intake: tickets into kb/delivery-plan.md] --> B[planner writes the task card from the ticket]
    B --> C{Checkpoint 1: developer approves the card}
    C -- corrections --> B
    C -- approved --> W[worktree and task branch per repository]
    W --> D[coder implements, with unit tests]
    D --> E[reviewer: CLEAN or RETURN]
    E -- RETURN, at most 2 --> D
    E -- CLEAN --> F[tester runs what can run: PASS, DEFECT or MANUAL]
    F -- DEFECT, at most 2 --> D
    F -- PASS or MANUAL --> G[docs-keeper: knowledge base and the outgoing texts]
    G --> H{Checkpoint 2: developer accepts the result and approves the texts}
    H -- remarks --> D
    H -- accept --> I[commit, push, draft pull request]
    I --> J[draft round: review bot and reviewer, fixes]
    J --> K[ready for review: the team's review and CI]
    K -- remarks or a red check --> D
    K -- merged --> L[card DONE, worktree removed on the developer's yes]
```

It stops and asks when a loop limit is reached, when only a person can answer, when a choice would change scope, architecture or security beyond the card, and before anything destructive or outward.

### The day

| When | Command | Result |
|---|---|---|
| Morning | `/checkup quick` | Where the sprint stands, what is next, what is urgent. Changes nothing |
| Before the daily | `/daily-prep` | A one-screen briefing from Jira, git, the pull requests and the inbox digests, with paste-ready messages |
| During the day | the inbox monitor (no command) | Every 30 minutes: new Slack and Teams messages into the day's digest, a banner for urgent ones |
| After a meeting or an answer | `/process-meeting` | Meeting record, answered questions applied everywhere, decisions, action items |
| Working | `/task` | One ticket from the card to a merged pull request |
| End of the day | `/worklog` | What was done per ticket, hours per ticket, texts to paste; a commit of the folder's own history |
| Before the sprint review | `/checkup`, then `/demo-prep` | A consistent knowledge base, then a run sheet |
| When the workflow itself misbehaves | `/claude-setup <problem>` | A setup-only session: root cause, proposal, fix, changelog |

The full reference is [guide/cheat-sheet.md](guide/cheat-sheet.md).

## What is inside

```
CLAUDE.md                     project map, tracker status mapping, hard limits, git rules; project values as placeholders
.claude/
  settings.json               allow, deny and ask lists, the attribution strings, the guard hook
  hooks/guard.py              reads every tool call; test_guard.py and test_guard_recheck.py hold its cases
  rules/                      writing-style.md (always), kb-conventions.md (in kb/)
  agents/                     planner, coder, reviewer, tester, docs-keeper, inbox-monitor
  skills/                     task, jira-intake, checkup, daily-prep, process-meeting, worklog, demo-prep,
                              claude-setup, verification-before-completion, systematic-debugging
  scripts/                    kb_lint.py, setup_check.py, kb_section.py (prints sections of a kb file),
                              install_guard.py (the only way a new guard is put in place),
                              sync_clone_settings.py (the lists into every clone),
                              inbox_monitor.sh and inbox-monitor.plist (the launchd job)
  CHANGELOG.md                the history of every setup change, with why, files, test and what was not verified
kb/                           empty knowledge base: router, tables, templates
docs/                         documents as received (content never edited)
outbox/                       texts that go out, one folder per ticket; nothing leaves before approval
local/                        local-only helper files; guard.last-good.py is the recovery copy of the guard
product/<repo>/               (you add them) the team's repositories; their own rules win and are never edited
product/task-worktrees/       one git worktree per task and repository, made by /task
guide/                        cheat sheet, upgrade notes, adaptation guide, lessons, open points
```

## Start a project

1. Clone this branch into the project's working folder. Either delete its `.git` and run `git init -b history` (a local history without a remote, as `CLAUDE.md` §Git describes), or keep nothing and work without history.
2. Fill the placeholders and replace the example names. `python3 -I .claude/scripts/setup_check.py` lists every `{{...}}` that is left. The example names are found with `grep -rn "PROJ\|Acme\|acme-" CLAUDE.md kb .claude guide`:

   | Example | Replace by | Where it matters most |
   |---|---|---|
   | `PROJ` | the key of your tracker project | `guard.py` (`TASK_BRANCH`, `COMMIT_SUBJECT`), `kb_lint.py` (`TASK_KEY`, the `tasks/` glob), `settings.json`, the skills |
   | `Acme` | your GitHub organisation | `guard.py` (the `gh` checks), `settings.json`, the skills |
   | `acme-orchestrator`, `acme-voice-gw`, `acme-backend`, `acme-infra` and the short names `orchestrator`, `voice-gw`, `backend`, `infra` | your repositories and their short names | the test tables, `kb/repos/`, `CLAUDE.md` §Git (commit subject per repository) |
   | `{{WORKING_FOLDER}}` | the absolute path of the folder | `.claude/settings.json` (the hook command), `.claude/scripts/inbox-monitor.plist` |
   | the three connector IDs `11111111-...`, `22222222-...`, `33333333-...` | the IDs of your Slack, Atlassian and Microsoft 365 connectors as the desktop app names them | `settings.json`, `.claude/agents/inbox-monitor.md` |

   Change the tests with the guard: after the replacement `python3 -I .claude/hooks/test_guard.py` must pass again.
3. Register the guard for every session on the machine: copy the `hooks` block of `.claude/settings.json` into `~/.claude/settings.json`. From then on a broken guard blocks every Claude Code session that touches the folder; the recovery is in [guide/cheat-sheet.md](guide/cheat-sheet.md) §Guardrails.
4. Clone the team repositories into `product/` under their GitHub names, then run `python3 -I .claude/scripts/sync_clone_settings.py`: it writes the lists into each clone's untracked `.claude/settings.local.json`.
5. Fill the knowledge base from the sources you may read: the repositories (`kb/repos/<short name>.md` from `kb/repos/_template.md`, one per repository), the wiki (`kb/sources/confluence-index.md`), the board (`jira-intake`). Give every team skill a verdict in `kb/repos/team-skills.md` and keep `SKILL_NEVER` in the guard in line with it.
6. Rewrite the stack knowledge if your product is not realtime voice code ([guide/adapting.md](guide/adapting.md), the last sections).
7. Optional: the inbox monitor. Copy `.claude/scripts/inbox-monitor.plist` to `~/Library/LaunchAgents/` and load it; it needs the Slack and Microsoft 365 connectors and the allow rules that are already in `settings.json`.
8. Seed `kb/sent-messages.md` with a few real messages of yours, so that drafts sound like you from day one. From then on: `/task`.

## Checks

```
python3 -I .claude/scripts/kb_lint.py        # kb lint: clean
python3 -I .claude/scripts/setup_check.py    # setup check: clean once the placeholders are filled and the hook is registered
python3 -I .claude/hooks/test_guard.py       # the last line names how many cases passed; all of them must
```

On this branch as it stands: the linter is clean, the guard table passes (1125 of 1125), and the setup check reports only the placeholders, the hook path that is still a placeholder and the example rows of the team skills table.

Changes to the setup go through `/claude-setup` in a session of their own. A change of the guard is made in a copy, with the failing cases added to the test table first, and put in place only with `install_guard.py`.

## Guardrails that hold everything together

- Git: read-only commands freely. Every write asks, except the standard steps of `/task` in their exact form, whose texts the developer approved with a fingerprint in the task card. Never a push to a protected branch, never a force-push, never a merge of a pull request.
- Outside systems: the tracker, the wiki, the chats, the cloud account and LiveKit Cloud are read-only. A status move or a comment is drafted; the developer makes it.
- Team repositories: their agent rules, CI files and code owners are followed and not changed. A team skill runs only with a verdict in `kb/repos/team-skills.md`.
- Facts: never invented. Unknown becomes a question in `kb/open-questions.md`.
- Evidence: nothing is "done" without a check run in the same session.
- Nothing of the working folder reaches a team repository: no kb text, no internal ID, no mention of the setup. The one ID that goes out is the ticket key.
- AI marks: the reference team's own rule asks for a `Co-Authored-By` trailer and a pull request footer, so this variant writes exactly those and nothing else. `main` forbids every AI mark. Decide per project (`CLAUDE.md` §Git, `attribution` in `settings.json`, `TEAM_TRAILER` in the guard).

What the setup does not cover, and the limits no setting removes: [guide/open-points.md](guide/open-points.md). Why each rule exists: [guide/lessons.md](guide/lessons.md).
