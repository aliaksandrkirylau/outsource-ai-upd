# Workflow cheat sheet

Commands with run examples, the task pipeline, where facts live and what Claude will not do without you. Kept current by `/claude-setup`.

## The day

| When | Command | What you get |
|---|---|---|
| Morning | `/checkup quick` | Where we are, what is next |
| Before the daily | `/daily-prep` | One-screen briefing |
| After any meeting | `/process-meeting` | Paste the transcript or the answers |
| Working | `/task` | Approve the card, accept the result: commit and push follow |
| End of day | `/worklog` | Day summary for the customer |
| Day before the demo | `/checkup`, then `/demo-prep` | Clean kb, then the run sheet |

## I need to

| Situation | Do this |
|---|---|
| Where are we, what is next, what burns | `/checkup quick`: status only, changes nothing |
| kb feels messy, stale or contradictory | `/checkup`: fixes, archive (asks first), one-question grill, status |
| Prepare for the daily | `/daily-prep`: one screen (status, blockers and needs, ask today, FYI, chat message). After sending, say "sent" and paste the text as sent: the questions get status `sent` |
| Sent a prepared message outside the daily | `/process-meeting` and paste the text as sent; the questions get status `sent` and the text is kept in `kb/sent-messages.md` (the tone reference for later drafts) |
| What did I promise, what do I owe | `kb/actions.md`; `/daily-prep` shows your due to-dos |
| Customer answered in chat or email | `/process-meeting` and paste the answers |
| Meeting happened (daily, demo, call) | `/process-meeting` and paste the transcript or notes; it never works from memory |
| New file appeared in `docs/` | `/process-meeting docs/<file>`: a new `S-NN` in `kb/sources/` |
| Take the next task by plan | `/task` |
| Take a specific task | `/task T-007` |
| Unplanned task | `/task fix the login redirect on Safari`: it proposes an ID and a week |
| Accept a finished task | Answer "accept" at checkpoint 2, or `/task accept T-NNN` in a new session; it then commits and pushes the task (one permission click) |
| Commit or push | After "accept" in `/task`: automatic, one permission click. Any other commit: say "commit" yourself; settings ask you to confirm the git command |
| A backlog finding should be fixed in a task | Its `Task` cell names that T-NNN; the planner then puts it into the card scope by itself. Open findings with no live task: `/checkup` asks (assign, keep, drop) |
| Something is broken | Describe the symptom and the reproduction; root cause first (`systematic-debugging`) |
| Close the day | `/worklog`; paste the English block to the customer |
| Day off | `/worklog 2026-01-01 day off`: Hours 0 |
| Prepare the demo | `/checkup`, then `/demo-prep`: a run sheet with the commands and the steps |
| Tidy `docs/` (move, rename, delete) | `/checkup` (full run only): it lists the changes and applies what you approve; every write into `docs/` asks you |
| Check the kb tables | `python3 -I .claude/scripts/kb_lint.py`: cell counts, statuses, IDs, dashes |
| Customer asked for something new | `/process-meeting`: it lands as a `scope-request` in the backlog and waits for your decision |
| Workflow misbehaves or needs a change | `/claude-setup what went wrong or what to change` in a separate session |
| Find a decision or question | `grep -n -A 12 "^### D-005" kb/decisions.md`; not there? `grep -rn "D-005" kb/archive` |

## Commands

How to read arguments: `[x]` optional, `a | b` one of them, `YYYY-MM-DD` defaults to today or the next demo. No argument is ever required. Text can go right after the command or on the next lines of the same message. Plain words work too ("prepare me for the daily", "process the meeting", "close the day", "what is the status"), in any language; `/task` and `/claude-setup` start only by the slash command.

### `/task [T-NNN | text | accept T-NNN]`

| Run | Meaning |
|---|---|
| `/task` | Next task by the plan rule |
| `/task T-005` | This task |
| `/task add CSV export to the audit page` | New task; it proposes an ID and a week |
| `/task accept T-005` | Accept in a new session |

You do: checkpoint 1 (approve the card) and checkpoint 2 (accept). Everything between runs without you. Accept also commits and pushes the task.
Writes: `kb/tasks/T-NNN-slug.md`, code in `product/`; the docs-keeper updates plan, decisions, backlog, worklog.

### `/checkup [quick]`

| Run | Meaning |
|---|---|
| `/checkup quick` | Status only, changes nothing |
| `/checkup` | Full run, then status |

Full run: kb consistency (IDs, statuses, the same fact in two files, stale items, the lint script, open findings with no live task), mechanical fixes, setup check (report only, with a ready `/claude-setup` line), archive of closed items to `kb/archive/` after one "ok", tidy `docs/` after your "ok", grill (one question with options, at most 5), status.
Status: stage, tasks done and left (no verdict on pace), current and next task, blockers, urgent questions, your overdue to-dos, decisions to accept, kb health. Only for you: nothing for the customer.

### `/daily-prep [YYYY-MM-DD]`

You get one screen, at most 20 lines, no script: Status (done, today), Blockers and needs, Ask today (at most 3, with addressee), FYI (at most 2), Chat later (a paste-ready message in your voice), and your due to-dos.
Writes: `kb/prep/daily.md`, overwritten every run.

### `/process-meeting [path | pasted text]`

| Run | Meaning |
|---|---|
| `/process-meeting` plus pasted text | Transcript, notes or customer answers in the same message |
| `/process-meeting docs/<new file>` | New or updated document |
| `/process-meeting sent Q-12 and Q-13 today` | A prepared message went out outside the daily |
| `/process-meeting` | Alone: it asks you to paste |

Updates: meeting notes (record only), answered questions and every file they affect, sent messages word for word, action items, customer decisions, explicit requirements, scope requests, discrepancies, risks, plan dates, overview, a worklog bullet. A transcript from outside the folder is copied to `docs/meetings/` (one confirmation).
You get, short: what was settled, what waits for your decision, your new to-dos, a follow-up message if needed.

### `/worklog [YYYY-MM-DD] [day off]`

Writes `kb/worklog/<date>.md`: hours, 3 to 6 plain bullets "For the customer", a Refs line. You get a paste-ready English block. Calls, setup and research leave no file: tell it about them.

### `/demo-prep [YYYY-MM-DD]`

Writes `kb/prep/demo.md`, a run sheet: Before (commands), Show (click, say, data to paste), Live part, After (commands), If asked, Ask the customer. Lists, a week summary or a dry run only when you ask. Run `/checkup` first.

### `/claude-setup [problem | change]`

| Run | Meaning |
|---|---|
| `/claude-setup planner writes cards that are too long` | A problem you saw |
| `/claude-setup add a reminder about hours to /worklog` | A change you want |

A separate session that works only on the setup. Flow: evidence, root cause with `file:line`, proposal with ripple, **your approval**, edit, checks, `.claude/CHANGELOG.md`, this page.

## The `/task` flow

Steps marked YOU need you.

1. **Select.** The first `todo` row in `kb/delivery-plan.md` whose `Depends on` tasks are `done` and whose `Needs` questions are answered or closed. Rows stand in the order of work. Your argument overrides.
2. **Card.** The planner writes `kb/tasks/T-NNN-slug.md` (`DRAFT`). Every `open` or `planned` backlog row whose `Task` is this task goes into scope with a criterion; one that does not fit is listed as "move to T-NNN" or "drop", never left out silently.
3. **YOU: checkpoint 1.** Goal, scope in and out, criteria with how each is checked, approach, risks, questions. Answer "approve" or correct (grill: 3 to 5 questions with recommended answers). Uncommitted repo changes? It asks to commit first. (`CONFIRMED`)
4. **Build.** coder, then reviewer (RETURN at most 2 times), then tester (DEFECT at most 2 times; MANUAL becomes a check for you). (`IN-PROGRESS`)
5. **kb.** The docs-keeper writes the Final report, `proposed` decisions, findings, the worklog bullet. (`READY-FOR-CHECK`)
6. **YOU: checkpoint 2.** Each criterion PASS or MANUAL, new decisions, checks run with counts, steps to check by hand, findings. Answer "accept" or give remarks (the remarks loop has no limit).
7. **YOU: accept.** Task `DONE`, plan row done, decisions `accepted`, the pulled backlog rows `done`. Then it checks your git identity and the file list, and runs one `add && commit && push`: you click the permission prompt once. Report: hash, message, push result, next task. A failed push leaves the commit local (no force-push, no retry without the sandbox).

It stops and asks you when: a third RETURN or DEFECT; customer information is missing (it logs a question, sets `BLOCKED: Q-NN`, offers the next task); a choice changes scope, architecture or security beyond the card; anything destructive or outward (deploy, the customer's systems, any git write except the commit and push after your accept); at accept, a wrong git identity, a file that looks like a secret, or a file that was already changed before the task.

## Agents and background skills

Launched by `/task`; you never call them.

| Agent | Model | Does |
|---|---|---|
| planner | Opus | Task card with testable criteria; pulls in the backlog rows of the task |
| coder | Sonnet; Opus for authentication, access, audit, tokens, sandboxing and from the second return | Code and unit tests; fixes RETURN, DEFECT and your remarks |
| reviewer | Opus | Review against the card, the conventions and security; never edits code. CLEAN or RETURN |
| tester | Sonnet | Runs the system, adds acceptance and end-to-end tests. PASS, DEFECT or MANUAL |
| docs-keeper | Sonnet | Keeps the kb consistent; `/checkup` and other skills also use it |

| Skill (automatic) | Rule |
|---|---|
| verification-before-completion | No "done" or "works" without a check run in this session |
| systematic-debugging | Root cause before a fix; known traps of the project first |
| ui-kit | Any UI work follows the customer's design system in `docs/` plus the product rules |

## Where what lives

Router: `kb/README.md`.

| Question | File | Note |
|---|---|---|
| Project, people, glossary, rhythm | `kb/overview.md` | |
| What to build, priority | `kb/requirements.md` | FR, NFR; core, stretch, out |
| This week, next task, next demo | `kb/delivery-plan.md` | T-NNN list and statuses |
| What was decided and why | `kb/decisions.md` | Append-only; grep by D-NNN |
| What we still need from the customer | `kb/open-questions.md` | open, sent, deferred, answered, closed |
| Promises and to-dos, yours and the customer's | `kb/actions.md` | A-NN; open, done, dropped |
| What you really sent, word for word | `kb/sent-messages.md` | Append-only; the tone reference for drafts |
| Latest briefing for the daily or demo | `kb/prep/` | Overwritten every run; not a source of facts |
| Sources contradict each other | `kb/discrepancies.md` | X-NN |
| Blockers, risks, tech debt | `kb/risks.md` | B, R, TD |
| Ideas, findings, scope requests | `kb/backlog.md` | BL-NN; the `Task` column puts a row into that task's card |
| Closed items | `kb/archive/` | Moved by `/checkup`; only for ID lookups; appears with the first move |
| One task end to end | `kb/tasks/T-NNN-*.md` | Card, approval, review, tests, report |
| What was done on a day | `kb/worklog/YYYY-MM-DD.md` | Append-only |
| What was said and decided at a meeting | `kb/meetings/` | Record only, append-only |
| Customer documents as text | `kb/sources/` | Index S-NN in its README |
| Structure of dated files | `kb/templates.md` | Worklog day, meeting record, source extract |
| Customer originals | `docs/` | Content never edited; `/process-meeting` adds, a full `/checkup` tidies; every write asks you |
| Files for the customer | `outbox/` | You send; no internal IDs, no AI |
| Product code | `product/` | git; its own `CLAUDE.md` |
| Project map and rules | `CLAUDE.md` | Loads every session |
| Git guard, attribution off | `.claude/settings.json` | Asks before commit and push and before a write into `docs/` |
| kb table check | `.claude/scripts/kb_lint.py` | Run by the skills after they write to kb |
| Writing rules | `.claude/rules/writing-style.md` | Always loaded |
| kb rules: IDs, headers, statuses, archive | `.claude/rules/kb-conventions.md` | Loads when working in `kb/` |
| Agents and skills | `.claude/agents/`, `.claude/skills/` | Changed only via `/claude-setup` |
| History of setup changes | `.claude/CHANGELOG.md` | Append-only |

IDs: S source, FR and NFR requirement, D decision, Q question, A action, X discrepancy, B blocker, R risk, TD tech debt, BL backlog, T task, E estimate line. IDs are never reused or deleted; closed items move to `kb/archive/` and keep their ID.

## Guardrails

What Claude does not do on its own.

| Area | Rule |
|---|---|
| Git | Read-only commands freely. Any write (add, commit, push, checkout, reset, stash and the rest) only on your word; your accept in `/task` counts as that word for the task's commit and push, and the permission prompt still shows. Your identity only; no co-author, no AI marks, no task IDs in messages. Subagents never commit |
| Customer | Drafts only. Never posts to a chat, a tracker or email |
| Asks first | Deleting files, `rm -rf`, global installs, writing outside the folder, database drop or truncate, the customer's cloud, deploy, DNS, customer accounts |
| Facts | Never invents a requirement or a number. Unknown becomes a Q-NN in `kb/open-questions.md` |
| Scope | New customer wishes go to the backlog as `scope-request`; applied only after your decision |
| Writing | Files in English, chat in your language. No em or en dashes; ranges with "to". To you: words first, the ID in brackets, short by default. Customer drafts in your voice (`kb/sent-messages.md`): no task IDs, no tools, no AI |
| Dates | Days and estimates only organise the work. Never a reason to cut scope, split a task or call the project behind |
| `docs/` | Content is never edited. Adding a received file: `/process-meeting`. Moving, renaming, deleting: only a full `/checkup` or you, after your approval |
| Not in the product repository | `kb/`, `outbox/`, customer documents, secrets |
