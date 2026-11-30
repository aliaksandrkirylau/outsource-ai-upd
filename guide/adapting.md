# Adapting the setup to another project

The setup was shaped by one kind of project (the conditions table in `README.md`). This guide says what to change when your project differs.

It was written for the first variant (the `main` branch: one developer, a customer, no tracker, direct commits), and its sections still describe the way from there. This branch is where that way led on a second project. The table says which sections were applied here, so you read them as a record of what was done, and which were not, so you read them as untested notes.

| Section | On this branch | Where to see it |
|---|---|---|
| A tracker | Applied, option A: the tracker owns the task list, the ticket key is the task ID. Jira only, read-only: status moves and comments are drafted, the developer makes them | `.claude/skills/jira-intake/`, `CLAUDE.md` §Jira, `kb/delivery-plan.md`, `kb_lint.py` (`TASK_KEY`) |
| A team instead of one developer | Not applied. Still one developer in the folder. What changed is the other side: a team of colleagues instead of a customer (wording, the communication profiles in `kb/comms/`, the inbox monitor) | `.claude/rules/writing-style.md` §Text for the team, `.claude/agents/inbox-monitor.md` |
| Pull requests and CI | Applied, and taken further: a worktree per task and repository, outgoing texts approved with a fingerprint, a draft round with the team's review bot, review and CI rounds until the merge, a new status `IN-REVIEW` | `.claude/skills/task/SKILL.md` Steps 3, 7 and 8, `CLAUDE.md` §Git |
| An existing codebase | Applied, for several repositories that belong to the team: the notes live in `kb/repos/<short name>.md`, never inside a repository; `guide/product-CLAUDE.template.md` is not used here | `kb/repos/_template.md`, `kb/repos/team-skills.md` |
| Fixed price, sprints, estimates that matter | Applied for sprints: estimates and sprint dates come from the tracker and belong to the team; facts are reported, scope is never changed on their account | `.claude/rules/writing-style.md` §Time and scope |
| A different rhythm with the customer | Applied: a daily stand-up and a sprint review inside a team; the day report became a worklog per ticket | `daily-prep`, `demo-prep`, `worklog` |
| The product is not a web application with sign-in | Applied: realtime voice code, a Java backend, Terraform. No user interface, so the `ui-kit` skill is gone. Your product needs its own rewrite of the same four places | `.claude/agents/reviewer.md`, `planner.md`, `/task` Step 4, the proof table |
| Not in this guide before | Enforcement by a guard hook with a test table; the working folder as a local git repository; read-only channels to the wiki, the chats, the cloud and LiveKit Cloud | `.claude/hooks/`, `guide/upgrade-notes.md` |

Two things to rename when your project is not this one: the tracker key, organisation and repository names that stand in the files as examples (`README.md`, Start a project), and `kb/voice.md`, the file for the developer's own area, with its headings.

## How to make a change

1. Open a separate session and type `/claude-setup <what you want to change>`. The session then works only on the setup.
2. The skill finds every file the change touches (its reference map), proposes the change with the ripple, waits for approval, applies it, verifies it and writes an entry into `.claude/CHANGELOG.md`.
3. Test in a new session: skills and agents are loaded at session start.

Change one condition at a time. After each change run `/checkup`: its setup check reports dangling references and contradicting instructions.

## What to keep

These are the parts that made the workflow reliable. Changing them is possible, but know what you give up (`guide/lessons.md`).

- Two human checkpoints per task: the card before any code, the result before any commit.
- Separate roles: the reviewer never edits code, the tester reruns everything and never trusts a report, only the docs-keeper edits the knowledge base outside a task file.
- Acceptance criteria that name how they are verified.
- One fact in one place, with a source and an ID; append-only logs; exact status words; the linter.
- A customer wish never goes straight into the plan.
- Claude drafts, a person sends.

## A tracker (Jira and the like)

The reference project had no tracker: `kb/delivery-plan.md` is the task list and `kb/tasks/T-NNN-*.md` is the ticket. With a tracker, first decide who owns what.

| Question | Option A: the tracker owns the task list | Option B: the kb owns it, the tracker mirrors |
|---|---|---|
| Where a task is born | In the tracker. An intake step copies new issues into the plan table | In the plan table. A sync step creates or updates the issue |
| Task ID | The issue key (`ABC-123`) replaces `T-NNN` | `T-NNN` stays; the plan table and the card header get a `Tracker` field with the issue key |
| When it fits | The customer or a manager creates and prioritises tickets | The developer plans; the tracker is for visibility and time logging |

Files to change:

| What | Where |
|---|---|
| Access to the tracker | An MCP server or a command line tool for the tracker; list its read tools in the skills that need them. Keep write calls behind a permission prompt (`.claude/settings.json`, `ask`) |
| Intake: new and changed issues | A new step in `/task` Step 1 or a small new skill (for example `/sync-tracker`): read the issues assigned to the developer, add or update plan rows. An issue that changes scope is still a `scope-request` in `kb/backlog.md` first |
| The task card | `kb/tasks/_template.md`: a `Tracker:` header line. The planner reads the issue text and its comments as a source and cites it; the issue description is a claim, not a specification: unclear points still become questions |
| Status sync | `/task`: after checkpoint 1 move the issue to "in progress"; after the accept move it on and post a short comment. Map the statuses in one table in `CLAUDE.md` (`CONFIRMED`, `IN-PROGRESS`, `READY-FOR-CHECK`, `DONE`, `BLOCKED` against the tracker's workflow) |
| Task ID format (option A only) | `.claude/scripts/kb_lint.py` (`IDS["T"]`, the `tasks/T-*.md` glob, the `Depends on` pattern), `.claude/rules/kb-conventions.md`, `kb/README.md` §IDs, every skill that greps `T-NNN` |
| Comments in the tracker | They are text for the customer or the team: `.claude/rules/writing-style.md` §Text for the customer applies. Decide whether Claude may post them (then say so in `CLAUDE.md` §Always, which now forbids it) or only drafts them |
| Time logging | `/worklog`: add the hours per issue, or a step that drafts the tracker worklog entries. The "For the customer" block may become unnecessary |
| Questions to the customer | If they are asked as issue comments: `kb/open-questions.md` keeps the status, the `To` and `Sent` columns point to the issue |
| Guardrails | `CLAUDE.md` §Permissions: the tracker is an external system. Either "ask first" stays for every write, or you allow a named set of writes (transition, comment) explicitly |

Do not drop `kb/delivery-plan.md` even with option A. Agents need `Depends on`, `Needs` and the order of work in one greppable place, and the "Next task rule" works on it.

## A team instead of one developer

Every file says "the developer", meaning the person in the session. With several people the following stops being true.

| Assumption today | Change |
|---|---|
| The working folder is local and not in git | Make it a private shared repository (never the customer's product repository). `product/` stays a separate clone and is git-ignored there. Customer documents in `docs/` may need to stay out of it: check the contract |
| One writer of the knowledge base at a time | Status tables are edited in place and will conflict on merge. Options: short-lived branches with a kb-only merge right after each task; or split the busiest tables per area. Append-only files (decisions, meetings, worklog) merge well |
| "Next free number" for IDs | Two people take the same ID. Options: an ID block per person, a prefix per person, or IDs assigned only on the main branch by the docs-keeper at merge time. Update `.claude/rules/kb-conventions.md` §IDs and the docs-keeper |
| Every task belongs to the developer | Add an `Owner` column to the Tasks table of `kb/delivery-plan.md`; the "Next task rule" and `/task` Step 1 take only the owner's rows; `/checkup` reports rows without an owner |
| One worklog, one day report | `kb/worklog/YYYY-MM-DD-<name>.md`, or one file with a block per person. Update `/worklog`, the docs-keeper (step 7) and `kb/templates.md` |
| One voice towards the customer | `kb/sent-messages.md` per person, or one sender for the team. `/daily-prep` becomes per person, or one briefing built by the lead from everyone's work |
| The developer accepts their own task | Decide who accepts at checkpoint 2: the task owner, or a lead. With pull requests the human review moves there (next section) |
| Git identity in `CLAUDE.md` §Project | Per person: move it to `CLAUDE.local.md` (not shared) and have `/task` Step 7 read it from there |
| Decisions accepted by the developer | Decide who may accept a `proposed` decision. Add the rule to `.claude/rules/kb-conventions.md` and to the header of `kb/decisions.md` |

`/claude-setup` changes should go through review like code: the setup is now shared behaviour.

## Pull requests and CI

The reference project commits straight to the main branch after the accept. For a branch and pull request flow:

| What | Where |
|---|---|
| Branch at the start | `/task` Step 3: after approval create the task branch (a git write: it needs a rule in `CLAUDE.md` §Git, like the accept rule). The "base commit" recorded in `## Approval` stays the reviewer's diff base |
| Accept | `/task` Step 7: `git push origin <task branch>` and open the pull request with the tracker's or host's command line tool, under the developer's identity. Add the command to the `ask` list in `.claude/settings.json`. The pull request text follows the same rules as commit messages: no AI markers, no internal IDs unless wanted |
| Meaning of the accept | Today accept = done. With review after it, add a state between: either a new task status (ripple: `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Status words, `kb_lint.py` `TASK_STATUS`, the docs-keeper, `/task`, `/checkup`), or keep `DONE` at the accept and track the pull request in the plan row's `Notes` |
| Review remarks from people | They enter the same loop as the developer's remarks at checkpoint 2: coder, then reviewer on the delta, then tester |
| CI | After the push, read the CI result before reporting. A red pipeline is a `DEFECT` round. The tester's local run does not replace CI and CI does not replace the tester: CI cannot check the acceptance criteria of the card |
| The product repository's own rules | `product/CLAUDE.md` §Git must say the same as `CLAUDE.md` §Git. Two files that disagree was a real problem once |

## An existing codebase

The planner already looks at the code before writing a card. On a large existing product add:

- A first task that maps the code into `product/CLAUDE.md`: layout, commands, conventions, how to run and test locally, known traps. Without it every agent rediscovers the project.
- The baseline of failing tests and lint errors, recorded once, so that the tester judges only the delta (it already compares with a baseline).
- A rule in the planner for how much of the surrounding code a task may touch. The coder already refuses refactors outside the card.
- If the code lives in several repositories: `product/<name>/` each, the base commit and the pre-existing changes recorded per repository in `## Approval`, and Step 7 run per repository.

## Fixed price, sprints, estimates that matter

The rule "dates and estimates in days only organise the work, never a reason to cut scope or call the project behind" is a decision of the reference project (time and materials, the developer owns the pace). It appears in `CLAUDE.md` §Always, `.claude/rules/writing-style.md` §Time and scope, the planner ("never propose a split"), `/checkup` Step 7 ("no verdict on pace") and `/daily-prep` ("never comment on pace").

- Fixed price or a hard deadline: rewrite that rule in all five places. Then `/checkup` should report plan against actual, and the planner may propose a split with a reason.
- Sprints: the `Week` column and the "Weeks and demos" table become sprints; `/demo-prep` reads the sprint review date.
- Estimates: the plan has an `Estimate` column that only points to an estimate line. Add an actual-effort column if you need to compare.

## A different rhythm with the customer

| Your project | Change |
|---|---|
| No daily check-in | Delete `.claude/skills/daily-prep/`, its row in `CLAUDE.md` §Workflow and its mentions in `kb/README.md`. Questions are then sent through `/process-meeting` ("sent ...") or a written status update |
| A written status instead of a call | Keep `/daily-prep` and drop its blocks 1 to 4: block 5 is already a paste-ready message |
| No demo | Delete `.claude/skills/demo-prep/` and the `Demo` columns of the plan |
| No day report | Delete `.claude/skills/worklog/` and step 7 of the docs-keeper's "After a task" |
| Formal tone, email | `.claude/rules/writing-style.md` §Text for the customer describes an informal chat. Rewrite it; `kb/sent-messages.md` stays the tone reference whatever the tone is |

## The product is not a web application with sign-in

Stack-specific knowledge lives in four places. Rewrite them for your product:

- `.claude/agents/reviewer.md`, checklist item 5 (security) and item 6 (frontend).
- `.claude/agents/planner.md`, the rule about negative criteria for security-relevant tasks.
- `.claude/skills/task/SKILL.md` Step 4, the list of topics that switch the coder to the stronger model.
- `.claude/skills/verification-before-completion/SKILL.md`, the proof table; `.claude/skills/systematic-debugging/SKILL.md`, the trap families.

Everything else names no technology. Commands and conventions belong in `product/CLAUDE.md`, never in the agents.

No user interface or no customer design system: delete `.claude/skills/ui-kit/` and remove `ui-kit` from the `skills:` list of the coder and the reviewer.

Agents cannot run the product locally: the tester loses its main tool. Then most criteria end as `MANUAL` checks for the developer; consider a staging environment the tester may reach, and list it in `CLAUDE.md` §Permissions.

## Smaller switches

| Switch | Where |
|---|---|
| The language you talk in | `CLAUDE.md` §Always. Files stay English; changing that touches every skill |
| Models and cost | `model:` and `effort:` in `.claude/agents/*.md`; the escalation rule in `/task` Step 4. The reference split: Opus plans and reviews, Sonnet codes, tests and keeps the kb |
| The ban on em and en dashes | A house style rule. To drop it: `.claude/rules/writing-style.md` §Dashes, `check_dashes` in `.claude/scripts/kb_lint.py`, the verify step of `/claude-setup` |
| Loop limits (2 returns, 2 defect rounds) | `/task` Step 4 and the stop conditions |
| The name of the product folder | `product/` is used literally in `CLAUDE.md`, the agents and the skills: `grep -rn "product/" CLAUDE.md .claude guide` |
| A project-specific kb file (a domain model, an access model) | Add the file with the standard header, a row in `kb/README.md` §Where to find what and §Who writes what, and its name in `CELL_COUNT_ONLY` of `kb_lint.py` |
| Archive thresholds, stale-item thresholds | `/checkup` Steps 2 and 4 |

## What this setup does not do

- It does not run unattended. Both checkpoints need a person, and every commit shows a permission prompt.
- It does not talk to the customer.
- It does not estimate. Estimates come from the developer or a presale document and are only referenced.
- It does not deploy. Deployment and anything on the customer's systems is in the "ask first" list.
