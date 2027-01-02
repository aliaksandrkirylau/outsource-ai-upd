# Adapting the setup to another project

The setup was shaped by one kind of project (the conditions table in `README.md`). This guide says what to change when your project differs. A developer who joins an existing team with a tracker, a wiki, several repositories and pull requests starts from the team variant instead, an own small project without a customer from the personal one (`README.md` §Three variants). The other sections below were not run on a real project: they name the places that must change and the questions to settle, not tested recipes.

## After copying the template

1. Follow `README.md` §Start a project, in its order.
2. `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` names every placeholder and `TEMPLATE` comment left, a skill an agent lists that does not exist, a hook that is not wired, a git identity in `product/` that differs from `CLAUDE.md` §Project, and what the kb lint finds. An ERROR is fixed at once; a WARN names a file that is filled later (`LATE`).
3. Start the first task only when it reports no ERROR and the only WARN left is the `ui-kit` skill waiting for the customer's kit. A rule whose placeholder is empty or whose hook does not run fails without a sign.

## How to make a change

1. Open a separate session and type `/claude-setup <what you want to change>`. The session then works only on the setup.
2. The skill finds every file the change touches (its reference map), proposes the change with the ripple, waits for approval, applies it, verifies it and writes an entry into `.claude/CHANGELOG.md`.
3. Test in a new session: skills and agents are loaded at session start.

Change one condition at a time. After each change run `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`, then `/checkup`: its setup check reports dangling references and contradicting instructions.

## What to keep

These are the parts that made the workflow reliable. Changing them is possible, but know what you give up (`guide/lessons.md`).

- Two human checkpoints per task: the card before any code, the result before any commit.
- Separate roles: the reviewer never edits code, the tester never takes a report for a proof, only the docs-keeper edits the knowledge base outside a task file.
- Acceptance criteria that name how they are verified.
- One fact in one place, with a source and an ID; one writer per field; append-only logs; exact status words; the linter.
- A task is done when its commit is pushed, not when it is accepted.
- What goes out is checked by a hook (the commit check), not only by a written rule.
- A customer wish never goes straight into the plan.
- Claude drafts, a person sends.

## A tracker, pull requests, an existing team

All three together: take the team variant. It reads the tracker and the wiki without writing to them, keeps one card per ticket, works in one git worktree per task, opens pull requests and handles their review rounds. One of them alone on a solo project: the tables below.

### A tracker

Decide first who owns the task list.

| Question | Option A: the tracker owns the task list | Option B: the kb owns it, the tracker mirrors |
|---|---|---|
| Where a task is born | In the tracker. An intake step copies new issues into the plan table | In the plan table. A sync step creates or updates the issue |
| Task ID | The issue key replaces `T-NNN` | `T-NNN` stays; the plan table and the card header get a `Tracker` field with the issue key |
| When it fits | The customer or a manager creates and prioritises tickets | The developer plans; the tracker is for visibility and time logging |

| What | Where |
|---|---|
| Access to the tracker | An MCP server or a command line tool; list its read tools in the skills that need them. Keep write calls behind a permission prompt (`.claude/settings.json`, `ask`) |
| Intake of new and changed issues | A new step in `/task` Step 1 or a small new skill: read the developer's issues, add or update plan rows. An issue that changes scope is still a `scope-request` in `kb/backlog.md` first |
| The task card | `kb/tasks/_template.md`: a `Tracker:` header line. The issue text is a source the planner cites; it is a claim, not a specification: unclear points still become questions |
| Status sync | `/task`: which tracker move is due after checkpoint 1 and after the accept. Map the card statuses to the tracker's workflow in one table in `CLAUDE.md` |
| Task ID format (option A only) | `.claude/scripts/kb_lint.py` (`IDS["T"]`, the `tasks/T-*.md` glob, the `Depends on` pattern), `.claude/rules/kb-conventions.md`, `kb/README.md` §IDs, every skill that greps `T-NNN`. The commit check takes its ID prefixes from that table and asks about each in a commit message: decide whether the issue key belongs in commit messages before you list it there |
| Comments and time logging | Text for the customer: `.claude/rules/writing-style.md` §Text for the customer applies. Decide whether Claude may post (then say so in `CLAUDE.md` §Always, which now forbids it) or only drafts. `/worklog` may then give hours per issue |
| Guardrails | `CLAUDE.md` §Permissions: the tracker is an external system. Either "ask first" stays for every write, or a named set of writes is allowed explicitly |

Keep `kb/delivery-plan.md` even with option A: agents need `Depends on`, `Needs` and the order of work in one greppable place, and the "Next task rule" works on it.

### Pull requests and CI

This variant commits straight to the branch in `CLAUDE.md` §Project after the accept. For a branch and pull request flow:

| What | Where |
|---|---|
| Branch at the start | `/task` Step 3: after approval create the task branch (a git write: it needs a rule in `CLAUDE.md` §Git, like the accept rule). The base commit in `## Approval` stays the reviewer's diff base |
| Accept | `/task` Step 7: push the task branch and open the pull request with the host's command line tool, under the developer's identity; add the command to the `ask` list in `.claude/settings.json`. The pull request text is shown at checkpoint 2 like the commit message and follows the same rules: no AI marker, no internal ID |
| Meaning of `DONE` | Today: pushed. With review after it, add a status between (ripple: `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Status words, `kb_lint.py` `TASK_STATUS`, the docs-keeper, `/task` §Resuming a task, `/checkup`), and make `DONE` mean merged |
| Review remarks from people | They enter the same loop as the developer's remarks at checkpoint 2: coder, then reviewer on the delta, then tester |
| CI | After the push, read the CI result before reporting. A red pipeline is a `DEFECT` round. CI cannot check the acceptance criteria of the card, and the tester's local run does not replace CI |
| The product repository's own rules | `product/CLAUDE.md` §Git must say the same as `CLAUDE.md` §Git |

### Several people share this folder

Neither variant does this: every file says "the developer", meaning the person in the session.

| Assumption today | Change |
|---|---|
| The working folder is local | A private shared repository (never the product repository). `product/` stays a separate clone and is git-ignored. Customer documents in `docs/` may have to stay out: check the contract |
| One writer of the knowledge base at a time | Status tables are edited in place and conflict on merge. Short-lived branches with a kb-only merge after each task, or the busiest tables split per area. Append-only files merge well |
| "Next free number" for IDs | Two people take the same ID. An ID block or a prefix per person, or IDs assigned only on the main branch by the docs-keeper. Update `.claude/rules/kb-conventions.md` §IDs |
| Every task belongs to the developer | An `Owner` column in the Tasks table; the "Next task rule" and `/task` Step 1 take only the owner's rows |
| One worklog, one voice, one git identity | `kb/worklog/YYYY-MM-DD-<name>.md`; `kb/sent-messages.md` per person or one sender; the identity moves to `CLAUDE.local.md` and `/task` Step 7 reads it there |
| The developer accepts their own task and decisions | Decide who accepts at checkpoint 2 and who may accept a `proposed` decision |

`/claude-setup` changes then go through review like code: the setup is shared behaviour.

## An existing codebase

The planner already looks at the code before writing a card. On a large existing product add:

- A first task that maps the code: commands, layout, conventions and known traps into `product/CLAUDE.md`; components, data, external services and environments into `kb/architecture.md`. Without it every agent rediscovers the project.
- The baseline of failing tests and lint errors with its cause, recorded once, so that the tester judges only the delta.
- A rule in the planner for how much of the surrounding code a task may touch. The coder already refuses refactors outside the card.
- Several repositories: `product/<name>/` each, the base commit and the pre-existing changes recorded per repository in `## Approval`, and Step 7 run per repository. The team variant has this built.

## The stack

The agents name no technology. Commands, layout, conventions and known traps of the stack belong in `product/CLAUDE.md`, which every agent reads; never write them into an agent.

What the product is decides which rows of the second table apply; apply every row named.

| What the product is | Rows to apply |
|---|---|
| A web application with sign-in and a user interface | None: the reference case. "No user interface" only if the customer has no design system |
| A web application without sign-in | "Web knowledge" (its sign-in and access parts), "`product/CLAUDE.md`" |
| An API or backend without a user interface | "Web knowledge" (its frontend parts; the access parts too if it has no sign-in), "No user interface", "`product/CLAUDE.md`" |
| A command line tool, a library, a desktop or mobile app | "Web knowledge" (all of it), "No user interface" (unless it has screens), "`product/CLAUDE.md`" |

| Row | Change |
|---|---|
| Web knowledge | Four places hold it. Rewrite them: `.claude/agents/reviewer.md` (the security and the frontend items of its checklist); `.claude/agents/planner.md` (negative criteria for security-relevant tasks); `.claude/skills/task/SKILL.md` Step 4 (the topics that switch the coder to the stronger model); the signs of `high` in `.claude/rules/kb-conventions.md` §Risk and proof levels; the proof table of `verification-before-completion` and the trap families of `systematic-debugging` |
| No user interface | Delete `.claude/skills/ui-kit/` and the line `- ui-kit` under `skills:` in `.claude/agents/coder.md` and `.claude/agents/reviewer.md`; where nothing is left under `skills:`, delete the key too. That is all: every other mention says "when the project has it", and `setup_check.py` reports a skill listed that does not exist |
| `product/CLAUDE.md` | Delete the template's rows marked (web) and every other row that does not apply (the comment at the top of `guide/product-CLAUDE.template.md`) |
| A Python backend (uv, ruff, mypy, pytest) | Apply the stack pack: `guide/stack-packs/python-backend/README.md`. It fills `product/CLAUDE.md` and adds a review checklist and proof rules there; no agent or skill changes |
| Another stack | Fill `guide/product-CLAUDE.template.md` by hand on day one (`README.md` §Start a project). To reuse it on the next project, save the filled sections as a pack of the same three files |
| Agents cannot run the product locally | The tester loses its main tool: most criteria end as `MANUAL` checks for the developer. Consider a staging environment the tester may reach, and list it in `CLAUDE.md` §Permissions |

## Fixed price, sprints, estimates that matter

The rule "dates and estimates in days only organise the work, never a reason to cut scope or call the project behind" belongs to a time and materials project where the developer owns the pace. It stands in `CLAUDE.md` §Always, `.claude/rules/writing-style.md` §Time and scope, the planner ("never propose a split"), `/checkup` ("no verdict on pace") and `/daily-prep` ("never comment on pace").

- Fixed price or a hard deadline: rewrite that rule in all five places. Then `/checkup` should report plan against actual, and the planner may propose a split with a reason.
- Sprints: the `Week` column and the "Weeks and demos" table become sprints; `/demo-prep` reads the sprint review date.
- Estimates: the plan has an `Estimate` column that only points to an estimate line. Add an actual-effort column if you need to compare.

## A different rhythm with the customer

| Your project | Change |
|---|---|
| No daily check-in | Delete `.claude/skills/daily-prep/`, its row in `CLAUDE.md` §Workflow and its mentions in `kb/README.md`. Questions are then sent through `/process-meeting` ("sent ...") or a written status update |
| A written status instead of a call | Keep `/daily-prep` and drop its briefing blocks: the last block is already a paste-ready message |
| No demo | Delete `.claude/skills/demo-prep/` and the `Demo` columns of the plan |
| No day report | Delete `.claude/skills/worklog/` and the worklog paragraph of the docs-keeper's "After the developer accepts" |
| Formal tone | `.claude/rules/writing-style.md` §Text for the customer describes a friendly, informal tone (email included). Rewrite it for a formal one; `kb/sent-messages.md` stays the tone reference whatever the tone is |

## Smaller switches

| Switch | Where |
|---|---|
| The language you talk in | `CLAUDE.md` §Always. Files stay English; changing that touches every skill |
| Models and cost | `model:` and `effort:` in `.claude/agents/*.md`; the escalation rule in `/task` Step 4. The default split: Opus plans and reviews, Sonnet codes, tests and keeps the kb |
| When an agent compacts its context | `autoCompactWindow:` in `.claude/agents/*.md`, in tokens, at least 100000 (Claude Code 2.1.296 or later). It is a threshold, not a hard limit; too low, and the agent compacts again and again and loses details |
| What the commit check refuses or asks about | The patterns at the top of `.claude/hooks/commit_check.py` (AI marks, secrets files, key shapes, the private folders); the internal ID prefixes come from `kb/README.md` §IDs. Run `sh .claude/scripts/py.sh .claude/hooks/test_commit_check.py` after any change, and add a test row for the case that made you change it |
| A new kind of secrets file | Three places: a `Read(...)` rule in `permissions.deny` of `.claude/settings.json`, `SECRET_FILE` in `.claude/hooks/commit_check.py` (plus a test row), `.gitignore` |
| A new cloud or infrastructure command line tool | A `Bash(<tool> *)` rule in `permissions.ask` of `.claude/settings.json`, so it always prompts |
| A file that keeps a `{{PLACEHOLDER}}` on purpose | `KEEP` (it names placeholders and holds none) or `LATE` (filled later, reported as a warning) in `.claude/scripts/setup_check.py` |
| The ban on em and en dashes | A house style rule. To drop it: `.claude/rules/writing-style.md` §Dashes, `check_dashes` in `.claude/scripts/kb_lint.py`, the verify step of `/claude-setup` |
| Loop limit (2 blocking rounds) | `/task` Step 4 and the stop conditions |
| How much is checked | The risk table in `.claude/rules/kb-conventions.md` §Risk and proof levels; the time limits in `.claude/agents/reviewer.md` and `tester.md` §Limits |
| The target times of the fast and the full checks | `product/CLAUDE.md` §Commands |
| The name of the product folder | `product/` is used literally in `CLAUDE.md`, the agents and the skills: `grep -rn "product/" CLAUDE.md .claude guide` |
| A project-specific kb file (a domain model, an access model, people or a glossary split out of a long `kb/overview.md`, an environments table that outgrew `kb/architecture.md` §Where it runs) | Add the file with the standard header, a row in `kb/README.md` §Where to find what and §Who writes what, and its name in `CELL_COUNT_ONLY` of `kb_lint.py` |
| Archive thresholds, stale-item thresholds | `/checkup` |
| A local history of the working folder | Optional. `git init` in the folder, a branch that never gets a remote, a commit at the end of the day. The shipped `.gitignore` keeps `product/`, `docs/`, `outbox/` and `local/` out. It gives `git diff` for what a session changed in `kb/` and `git restore` for a wrong overwrite; it is no backup, and it is never pushed. The commit check lets internal IDs pass in this repository's own commit messages |

## What this setup does not do

- It does not run unattended. Both checkpoints need a person, and every commit shows a permission prompt.
- It does not talk to the customer.
- It does not estimate. Estimates come from the developer or a presale document and are only referenced.
- It does not deploy. Deployment and anything on the customer's systems is in the "ask first" list.
- It does not sandbox. A test run executes the product's code with the rights of your machine; the permission rules and the commit check read the text of a command, not what a program does when it runs. Keep no session with wide rights (a cloud admin profile, a production database) signed in while agents work.
- It does not replace your reading. The last guard before anything leaves is the permission prompt that shows the command: read it before you allow.
