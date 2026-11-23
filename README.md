# outsource-ai-upd

A Claude Code setup for delivering an outsourced software project: a knowledge base that agents can trust, a task pipeline with two human checkpoints, and the daily routine around the customer (daily check-in, meetings, demo, day report).

This repository is a ready working folder. Clone it, fill the placeholders, put the product repository into `product/`, and work through slash commands.

It is the second iteration of an internal framework ("outsource-ai"): this version is the one that was actually run on a customer project and corrected along the way. All project and customer details are removed.

## Conditions it was built for

Read this before you use it. The setup is not generic: every rule in it was shaped by one kind of project. Where your project differs, the setup needs changes, and [guide/adapting.md](guide/adapting.md) says which.

| Condition | In the reference project | What depends on it |
|---|---|---|
| Team | One developer, full-time. The developer is also the analyst, the tester of last resort and the person who talks to the customer | Every file says "the developer". There is one owner of every task, one worklog, one voice in customer drafts |
| Tracker | None. No Jira, no board. The plan, the tasks, the questions and the action items live in `kb/` as Markdown tables | `/task` picks the next task from `kb/delivery-plan.md`; nothing is read from or written to an external system |
| Contract | Time and materials. The day report goes to the customer every day | `/worklog`; the rule that dates and estimates never cut scope |
| Requirements | They arrive as customer documents, a kick-off and meeting answers, not as tickets. They are incomplete and contradict each other | Sources index, discrepancies log, open questions, `/process-meeting` |
| Customer rhythm | A daily check-in, a weekly demo, a chat channel. The developer posts everything personally | `/daily-prep`, `/demo-prep`, drafts in the developer's voice, "Claude never posts" |
| Code | A greenfield product in one repository. Work goes straight to the main branch: one commit per accepted task, no pull requests, no CI gate | `/task` Step 7 (commit and push after the accept), the reviewer and tester agents as the only review before the developer |
| Product | A web product with sign-in and access control, runnable locally by the agents (a local stack, a mock identity provider) | The security checklist of the reviewer, the negative access criteria of the planner, the tester that runs the system |
| Customer systems | Not reachable by agents (cloud, identity provider, mail). Anything there is a manual check or an explicit question to the developer | The `MANUAL` verdict, the "ask first" list |
| Language | The developer talks to Claude in their own language; every file is English | `CLAUDE.md` §Always, the writing rules |
| Working folder | Not a git repository. Only `product/` is one. The knowledge base stays on the developer's machine | "kb never goes into the product repository"; no merge conflicts in kb to think about |
| Tooling | Claude Code with subagents and skills; Opus for planning and review, Sonnet for coding, testing and kb upkeep | Agent frontmatter, the model rule in `/task` |

Proven: about three weeks of daily use on one real customer project (about 15 tasks through the full pipeline, about 150 logged decisions, about 70 customer questions, daily check-ins and weekly demos).

Not proven: anything in the right column of the adaptation guide. A team, a tracker, pull requests, an existing codebase and a non-web product were never tried with this setup.

## How it works

Three ideas carry the whole thing.

1. **The knowledge base is written for agents, not for people.** One fact lives in one place, every fact cites its source, every item has an ID, status words are exact so that skills can grep them. A linter (`.claude/scripts/kb_lint.py`) checks the tables. The developer never has to read it: skills turn it into short briefings.
2. **A task runs without the developer between two checkpoints.** The developer approves the task card (scope and testable acceptance criteria), then five agents do the work, then the developer accepts the result. Roles are separated on purpose: the reviewer never edits code, the tester never trusts the coder's report, only the docs-keeper touches the knowledge base.
3. **Claude drafts, the developer decides and sends.** No message to the customer, no commit, no change of scope happens without the developer. New customer wishes land in the backlog as scope requests and wait for a decision.

### The `/task` pipeline

```mermaid
flowchart TD
    A[Next row of kb/delivery-plan.md] --> B[planner writes the task card]
    B --> C{Checkpoint 1: developer approves the card}
    C -- corrections --> B
    C -- approved --> D[coder implements, with unit tests]
    D --> E[reviewer: CLEAN or RETURN]
    E -- RETURN, at most 2 --> D
    E -- CLEAN --> F[tester runs the system: PASS, DEFECT or MANUAL]
    F -- DEFECT, at most 2 --> D
    F -- PASS or MANUAL --> G[docs-keeper updates the knowledge base]
    G --> H{Checkpoint 2: developer accepts}
    H -- remarks --> D
    H -- accept --> I[one commit, push, next task]
```

It stops and asks the developer when a loop limit is reached, when only the customer can answer, when a choice would change scope, architecture or security beyond the card, and before anything destructive or outward.

### The day

| When | Command | Result |
|---|---|---|
| Morning | `/checkup quick` | Where the project stands, what is next, what is urgent. Changes nothing |
| Before the daily | `/daily-prep` | A one-screen briefing and a paste-ready chat message with the questions |
| After any meeting or customer answer | `/process-meeting` | Meeting record, answered questions applied everywhere, decisions, scope requests, action items |
| Working | `/task` | One task from the plan to an accepted, committed result |
| End of the day | `/worklog` | A short non-technical day report, ready to send |
| Before the demo | `/checkup`, then `/demo-prep` | A consistent knowledge base, then a run sheet: commands, clicks, what to say |
| When the workflow itself misbehaves | `/claude-setup <problem>` | A setup-only session: root cause, proposal, fix, changelog |

The full reference is [guide/cheat-sheet.md](guide/cheat-sheet.md).

## What is inside

```
CLAUDE.md                     project map and rules; the only file with project values (placeholders)
.claude/
  settings.json               asks before commit, push and any write into docs/; attribution off
  rules/writing-style.md      language, dashes, text for the developer, text for the customer
  rules/kb-conventions.md     IDs, sources, append-only files, status words (loads in kb/)
  agents/                     planner, coder, reviewer, tester, docs-keeper
  skills/                     task, checkup, daily-prep, process-meeting, worklog, demo-prep, claude-setup,
                              verification-before-completion, systematic-debugging, ui-kit (template)
  scripts/kb_lint.py          mechanical checks of the kb tables
  CHANGELOG.md                history of setup changes
kb/                           empty knowledge base skeleton: router, tables, templates
docs/                         customer documents as received (read-only for content)
outbox/                       files prepared for the customer
local/                        local-only helper files
product/                      (you add it) the git repository with the product code
guide/                        cheat sheet, adaptation guide, lessons, template of the product CLAUDE.md
```

## Start a project

1. Clone this repository into the project's working folder and delete its `.git` (the working folder is not a repository; if you want to version it, see the adaptation guide first).
2. Fill the placeholders: `grep -rn "{{" CLAUDE.md kb .claude`. `CLAUDE.md` §Project is the one place that holds the project values (customer, hours, branch, git identity, the language you talk in).
3. Put the customer's documents into `docs/` as received. Run `/process-meeting docs/<file>` for each: it gives the document a source ID and a text extract, and pulls requirements, questions and discrepancies out of it.
4. Clone or create the product repository in `product/` and set its repo-local git identity. The first code task creates `product/CLAUDE.md` from [guide/product-CLAUDE.template.md](guide/product-CLAUDE.template.md): commands, conventions, known traps.
5. Seed `kb/sent-messages.md` with a few real messages of yours, so that drafts sound like you from day one.
6. Decide what to do with the `ui-kit` skill: fill it when the customer's design system arrives, or delete it (see the comment inside).
7. Build the plan: ask Claude to draft `kb/delivery-plan.md` (weeks, demos, tasks) from the requirements and your estimate, then correct it. From then on: `/task`.

Check at any time: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on a healthy knowledge base.

## Adapting it

Use `/claude-setup` for every change to the setup: it carries a reference map (which files follow when one changes), asks for approval before editing and records the change in `.claude/CHANGELOG.md`.

Short version of [guide/adapting.md](guide/adapting.md):

| Your project has | Main changes |
|---|---|
| Jira or another tracker | Decide which side owns the task list. Add a tracker key to the plan and the task card, an intake step and a status sync at the checkpoints. Tracker writes are outward actions: draft first or ask first |
| A team | The working folder becomes a shared private repository; an owner per task; ID allocation without collisions; a worklog and a briefing per person |
| Pull requests and CI | `/task` Step 3 creates a branch, Step 7 pushes it and opens the pull request; accept no longer means merged |
| An existing codebase | A first task that maps the code into `product/CLAUDE.md`; the baseline of failing checks becomes part of every card |
| Fixed price or sprints | Rewrite the "Time and scope" rule; the plan's weeks become sprints; estimates start to matter |
| No daily, no demo, no day report | Delete the skill and its mentions; nothing else depends on them |
| A product that is not a web application | Rewrite the reviewer's security checklist, the planner's negative criteria and the proof table of `verification-before-completion` |

Why each rule exists, so you know what you lose when you remove it: [guide/lessons.md](guide/lessons.md).

## Guardrails that hold everything together

- Git: read-only commands freely; any write only on the developer's word. The accept in `/task` is that word for the task's own commit and push, and the permission prompt still shows. Commits go out under the developer's identity only: no co-author trailer, no AI marker anywhere.
- Customer: drafts only. Nothing is posted to a chat, a tracker or email.
- Facts: never invented. Unknown becomes a question in `kb/open-questions.md`.
- Scope: a customer wish is a scope request in the backlog until the developer decides.
- Evidence: nothing is "done" without a check run in the same session.
- `docs/`: content is never edited; every write asks.
- Text for the customer never mentions task IDs, agents or AI tooling.
