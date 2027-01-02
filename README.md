# outsource-ai-upd

A Claude Code setup for delivering an outsourced software project: a knowledge base that agents can trust, a task pipeline with two human checkpoints, and the daily routine around the customer (daily check-in, meetings, demo, day report).

This repository is a ready working folder. Clone it, fill the placeholders, put the product repository into `product/`, and work through slash commands.

It is the second iteration of an internal framework ("outsource-ai"): this version is the one that was actually run on a customer project and corrected along the way. All project and customer details are removed.

## Three variants

The repository holds three variants of the setup on three branches. They share the pipeline, the knowledge base model and the checks, and they never merge into each other: pick one.

| Variant | Branch | For |
|---|---|---|
| Solo (this one) | `main` | One developer alone on a customer project: no tracker, one product repository, a commit and push straight after the accept, the customer as the other side |
| Team | `variant/existing-team` | One engineer inside an existing team: a tracker and a wiki that are only read, several team repositories with their own rules, one git worktree per task, pull requests and their review rounds |
| Personal | `variant/personal` | Your own small project from a spec, without a customer: one checkpoint for the whole project, then it is built, checked and pushed without you |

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

Added after that run and not yet used on a real project in this variant: the commit check, resuming a task by the status of its card, `kb/architecture.md`, the setup check, the stack pack.

Not proven: the adaptation guide. A tracker, pull requests and an existing codebase are what the team variant is for; several people sharing one folder, a fixed price and a non-web product were never tried with either.

## How it works

Three ideas carry the whole thing.

1. **The knowledge base is written for agents, not for people.** One fact lives in one place, every fact cites its source, every item has an ID, status words are exact so that skills can grep them. A linter (`.claude/scripts/kb_lint.py`) checks the tables. The developer never has to read it: skills turn it into short briefings.
2. **A task runs without the developer between two checkpoints.** The developer approves the task card (scope and testable acceptance criteria), then five agents do the work, then the developer accepts the result. The effort follows the risk level of the card: a small task has one checker, a high-risk card is reviewed before any code. Roles are separated on purpose: the reviewer never edits code, the tester takes a receipt or a run of its own for proof, never the coder's word, only the docs-keeper touches the knowledge base.
3. **Claude drafts, the developer decides and sends.** No message to the customer, no commit, no change of scope happens without the developer. New customer wishes land in the backlog as scope requests and wait for a decision. What goes into a commit is checked by a hook, not only by a written rule.

### The `/task` pipeline

```mermaid
flowchart TD
    A[Next row of kb/delivery-plan.md] --> B[planner writes the task card]
    B --> C{Checkpoint 1: developer approves the card}
    C -- corrections --> B
    B -. high risk .-> R[reviewer checks the card] -.-> C
    C -- approved --> D[coder implements, with unit tests]
    D --> E[reviewer attacks the change, tester proves the criteria: at the same time]
    E -- RETURN or DEFECT, at most 2 rounds --> D
    E -- only notes --> N[coder fixes them, one short check]
    E -- clean --> G[docs-keeper updates the knowledge base]
    N --> G
    G --> H{Checkpoint 2: developer accepts}
    H -- remarks --> D
    H -- accept --> I[one commit and push, then the task is DONE]
```

It stops and asks the developer when a loop limit is reached, when only the customer can answer, when a choice would change scope, architecture or security beyond the card, and before anything destructive or outward. A session may end anywhere on the way: `/task T-NNN` reads the status of the card and goes on from there.

### The day

| When | Command | Result |
|---|---|---|
| Morning | `/checkup quick` | Where the project stands, what is next, what is urgent. Changes nothing |
| Before the daily | `/daily-prep` | A one-screen briefing and a paste-ready chat message with the questions |
| After any meeting or customer answer | `/process-meeting` | Meeting record, answered questions applied everywhere, decisions, scope requests, action items |
| Working | `/task` | One task from the plan to an accepted, committed result |
| End of the day | `/worklog` | A short non-technical day report, ready to send |
| Before an important delivery | `/checkup requirements` | Every requirement marked as done compared with the code: holds, missing, partial, contradicts |
| Before the demo | `/checkup`, then `/demo-prep` | A consistent knowledge base, then a run sheet: commands, clicks, what to say |
| When the workflow itself misbehaves | `/claude-setup <problem>` | A setup-only session: root cause, proposal, fix, changelog |

The full reference is [guide/cheat-sheet.md](guide/cheat-sheet.md).

## What is inside

```
CLAUDE.md                     project map and rules; the only file with project values (placeholders)
.claude/
  settings.json               no reading of secrets files; refuses force push, --no-verify, identity and remote
                              changes; asks before commit, push, writes into docs/, cloud tools, ssh, sudo,
                              global installs, DROP and TRUNCATE; bypass mode and attribution off; wires the hook
  hooks/run_commit_check.sh   the wired entry of the commit check; starts Python only for a commit or a push
  hooks/commit_check.py       reads every git commit and push before it runs; refuses or asks with the reason
  rules/writing-style.md      language, dashes, text for the developer, text for the customer
  rules/kb-conventions.md     IDs, sources, append-only files, status words, one writer per field (loads in kb/)
  agents/                     planner, coder, reviewer, tester, docs-keeper
  skills/                     task, checkup, daily-prep, process-meeting, worklog, demo-prep, claude-setup,
                              verification-before-completion, systematic-debugging, ui-kit (optional template)
  scripts/py.sh               starts every script with a Python that really works (on Windows `python3` can be a stub)
  scripts/checks.py           runs the full checks once per state of the code and keeps a receipt; a hard time limit for any command
  scripts/clock.py            minutes per step of a task
  scripts/kb_lint.py          mechanical checks of the kb tables
  scripts/kb_section.py       prints one section of a kb file, so an agent reads only its part
  scripts/setup_check.py      placeholders and TEMPLATE comments left, agents and their skills, hook wiring, line ends, Python, git identity,
                              the kb lint
  CHANGELOG.md                history of setup changes
kb/                           empty knowledge base skeleton: router, tables, templates, architecture
docs/                         customer documents as received (read-only for content)
outbox/                       files prepared for the customer
local/                        local-only helper files
product/                      (you add it) the git repository with the product code
guide/                        cheat sheet, adaptation guide, lessons, template of the product CLAUDE.md
  stack-packs/python-backend/ optional: ready conventions, review checklist and proof rules for a Python backend
```

## Start a project

1. Take the solo variant into the project's working folder: `git clone -b main <this repository> <working folder>`, then delete `<working folder>/.git` (the working folder is not a repository; a local history of it is an option, see the adaptation guide).
2. Fill `CLAUDE.md`: §Project is the one place for the project values (customer, hours, daily, demo, channel, branch, git identity; the language you talk in stands in §Always). The knowledge base points there and never repeats them. Delete the `TEMPLATE` comment at its top.
3. Set up `product/` by hand, in your own terminal, from the working folder. Claude cannot do this on purpose: `.claude/settings.json` refuses to change a git identity or a remote, so only you set them. Use the values of `CLAUDE.md` §Project:
   ```
   git clone <remote> product                         # an existing repository
   git init -b <branch> product                       # or a new one,
   git -C product remote add origin <remote>          #   with its remote
   git -C product config --local user.name "<git name>"
   git -C product config --local user.email "<git email>"
   ```
4. Fill `product/CLAUDE.md` from [guide/product-CLAUDE.template.md](guide/product-CLAUDE.template.md) (commands, conventions, known traps; delete the rows that do not apply, and its comment). Claude may draft it in a session; read it. For a Python backend apply [guide/stack-packs/python-backend](guide/stack-packs/python-backend/README.md) in the same step. Then make the first commit and push by hand:
   ```
   git -C product add CLAUDE.md
   git -C product commit -m "Add project conventions"
   git -C product push -u origin <branch>
   ```
5. Run `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` until it reports no ERROR (on Windows in Git Bash). Then start a session in the folder and ask which project agents it sees: planner, coder, reviewer, tester and docs-keeper must be named. If not, restart Claude Code in this folder. The WARN lines left name the files filled in the next steps: `kb/overview.md`, `kb/delivery-plan.md` and the `ui-kit` skill.
6. Put the customer's documents into `docs/` as received. Run `/process-meeting docs/<file>` for each: it gives the document a source ID and a text extract, pulls requirements, questions and discrepancies out of it, and fills `kb/overview.md`. A value no document gives is written `unknown (Q-NN)` with a question for the customer, never guessed.
7. `kb/sent-messages.md` is the tone reference for drafts. Empty is normal on day one; if you have a few real messages to this customer, paste them there.
8. Decide what to do with the `ui-kit` skill: fill it when the customer's design system arrives, or delete it (`guide/adapting.md` §The stack, row "No user interface").
9. Run `/checkup requirements` once all documents are in: it reads the whole list for vague words, contradictions and cases nobody described, and turns them into questions while an answer still costs nothing. You do not have to wait for the answers to go on.
10. Build the plan: ask Claude to draft `kb/delivery-plan.md` (weeks, demos, tasks) from the requirements and your estimate, then correct it. Ready for the first `/task` when the setup check reports no ERROR and at most the `ui-kit` WARN (its kit has not arrived).

Check at any time: `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` prints `kb lint: clean` on a healthy knowledge base.

## Adapting it

Use `/claude-setup` for every change to the setup: it carries a reference map (which files follow when one changes), asks for approval before editing and records the change in `.claude/CHANGELOG.md`.

Short version of [guide/adapting.md](guide/adapting.md):

| Your project has | Main changes |
|---|---|
| An existing team with a tracker, a wiki and pull requests | Take the team variant (§Three variants) |
| Only a tracker | Decide which side owns the task list. Add a tracker key to the plan and the task card, an intake step and a status sync at the checkpoints. Tracker writes are outward actions: draft first or ask first |
| Only pull requests and CI | `/task` Step 3 creates a branch, Step 7 pushes it and opens the pull request; `DONE` then means merged |
| Several people in one folder | The working folder becomes a shared private repository; an owner per task; ID allocation without collisions; a worklog and a briefing per person |
| An existing codebase | A first task that maps the code into `product/CLAUDE.md` and `kb/architecture.md`; the baseline of failing checks becomes part of every card |
| A Python backend | Apply the stack pack in `guide/stack-packs/python-backend/` |
| Fixed price or sprints | Rewrite the "Time and scope" rule; the plan's weeks become sprints; estimates start to matter |
| No daily, no demo, no day report | Delete the skill and its mentions; nothing else depends on them |
| A product that is not a web application with sign-in (an API, a command line tool, a library) | The table "What the product is" in `guide/adapting.md` §The stack names the rows to apply for each kind; everything else about the stack goes into `product/CLAUDE.md` |

Why each rule exists, so you know what you lose when you remove it: [guide/lessons.md](guide/lessons.md).

## Guardrails that hold everything together

- Git: read-only commands freely; any write only on the developer's word. The accept in `/task` is that word for the task's own commit and push, and the permission prompt still shows. Commits go out under the developer's identity only: no co-author trailer, no AI marker anywhere. The commit check refuses a commit that breaks this.
- Customer: drafts only. Nothing is posted to a chat, a tracker or email.
- Facts: never invented. Unknown becomes a question in `kb/open-questions.md`.
- Scope: a customer wish is a scope request in the backlog until the developer decides.
- Evidence: nothing is "done" without a check run in the same session.
- `docs/`: content is never edited; every write asks.
- Text for the customer never mentions task IDs, agents or AI tooling.
