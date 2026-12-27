---
name: task
description: >-
  Takes a task for the connected project in plain words and brings it to a commit: reads the map,
  has one coder make the change, runs the checks that fit, has a risky change checked independently,
  commits and pushes by the rule of the project card and keeps the map true. Also goes on after a
  break and takes several tasks in a row. Started only by typing /task.
argument-hint: "<what to change, in a sentence or a few> | (nothing: go on)"
disable-model-invocation: true
---

# /task: from a sentence to a commit

You are the orchestrator, in the main session. You decide, brief and keep `kb/`; you write no code of the project and read it only where the map leaves a question open.

Task: `$ARGUMENTS`

The routine is one script, `L="sh .claude/scripts/py.sh .claude/scripts/lane.py"`. It keeps the journal `kb/tasks.md`, brings the branch up to date, runs the full checks, commits and pushes by the rule of the card, and asks the commit check before each commit and push. You type no git command that changes `product/`.

| Argument | Do |
|---|---|
| A task | §One task |
| Several wishes in one text, or a large one | §Several |
| Nothing | §Go on |
| No `kb/project.md`, or `$L status` says the rules are not confirmed | Tell the user: `/connect <link or path>` first |

## One task

1. In one message: `$L status`, and read `kb/map.md` whole. The map says where the change belongs. It names no place: search `product/` for the two or three words of the task and read the one file that answers.
2. Decide, without the user:
   - **The reading.** What is different afterwards, in one to four lines. Two readings that give the user different results, and neither is plainly meant: one question with your proposal, the only one of the task. Everything else: the simplest reading, written down as assumed.
   - **The risk**, by `CLAUDE.md` §Risk and the map's §Fragile places.
   - **The size.** Tiny: one place, no sign of `high` (a text, a constant, a small condition). Large: more than about three modules or twenty minutes of a coder: §Several. Usual: the rest.
   - **A name**: two or three lower-case words (`stats-command`).
3. `$L start <name> [--risk high] -- "<the user's text>"`. Then add to the task's section of `kb/tasks.md`: `- Done when:` (the reading), `- Where:` (the files the map names), `- Assumed:` when there is something.
   A `STOP` here is the user's to settle, and you touch nothing: changes in `product/` that no task made, a `.env` in `product/`, a branch that went apart from the remote. Tell them in two lines, with the command the script names.
4. One `coder`, with the model `start` prints. Its brief: §Briefs.
5. The coder is back, green:
   - **Tiny**: `$L land <name> -m "<message>" --quick`.
   - **Usual**: look at the change yourself, two minutes: `git -C product diff --stat`, and the diff when it is under about 200 lines. Does it do what was asked; nothing beyond the task (a refactoring, reformatted lines, a new dependency nobody asked for); nothing of this folder in it; no secret. One point or more: back to the same coder (SendMessage), once. Then `$L land <name> -m "<message>"`, with a timeout of 330 seconds: it runs the full checks when the card names them.
   - **High**: `checker`, `check <name>`, with the one to three attacks that fit. `OK`: land as a usual task, without your own look. `RETURN`: the points to the same coder, then the same checker, `later round`. A second `RETURN` that still holds: `$L drop <name> "<the reason>"`.
   - The message: in the project's style (the card; the brief shows the last commits), about what changed for the user. No word about agents, tools or this folder.
6. What `land` can answer:
   - `RED`, the full checks fail: nothing is committed. The output goes to the same coder, once. Red again: a fresh `coder` on Opus with the history. Still red: `$L drop <name> "<the reason>"`.
   - Exit code 5, the commit check said no: fix the cause (the message, a secret in a file), then the same call.
   - A hook of the project said no: its output goes to the coder.
   - Exit code 4, committed and not pushed: the commit is safe in the clone. It goes into the report with `$L push`; never force.
7. Keep the knowledge true, in one message: the coder's `Map:` lines into `kb/map.md`; a new command or setting into the card; findings outside the task into `kb/tasks.md` §Findings, one line each. A change that made no line wrong changes nothing here. A large change: `scout`, `revise the map: <what changed>`.
8. The report, in the user's language, four to eight lines: what is different now, in words; the commit and where it is (pushed to which branch, or only in the clone); what was checked and how; **what was not tried and the steps for the user to try it**; how the change reaches the users (the card, `Deploy`), which the flow never does; findings worth a look.

## Several

Tasks given together, or a large one cut into two to four that each work alone: `$L add <name> [--risk high] -- "<text>"` for each first, so that a break loses none. Then one after another through §One task, each landed by itself, and one report at the end with a line per task. A task that fails is dropped with its reason and the next one goes on, unless it rests on the failed one. Never two coders at once: `product/` is one working copy.

## Go on

`$L status` shows what is open.
- A task in progress: `$L start <name>` takes it up, then a `coder` with `The work may be half done: look at the working tree first.`
- Tasks that wait (`todo`): §One task for the first, from step 3.
- Commits that are not pushed while the rule is `working` or `separate`: `$L push [<name>]`.
- A dropped task the user wants again: `$L start <name>`; its section names the stash that holds the earlier attempt (`git -C product stash show -p` shows it).
- Nothing open: say so in two lines.

## What is checked when

| Check | Who and when | Time | Never |
|---|---|---|---|
| One test file | The coder, while working | Seconds | |
| The tests of what was touched | The coder, once at the end | Budget 30 s, limit 120 s | The whole suite |
| One real use of the changed thing | The coder, once, where that is safe | Limit 60 s | With the user's settings, against a real service or database |
| The orchestrator's look at the diff | A usual task | 2 minutes | Tiny and `high` tasks |
| The independent check | A `high` task | 6 minutes, a later round 2 | The full checks |
| The project's full checks | `land`, once per task, when the card has the row; a green receipt for the same code is reused | Budget 120 s, limit 300 s | A tiny task (`--quick`); a project whose checks are slow, red or missing |

A project without tests gets no test suite: a test only for what the task touches in money, access and data. What was red at connecting is not the task's fault and not its job.

## Briefs

A brief is one or two lines: the agent gets everything else from `$L brief <name>`, its first command. Never paste file contents. A later round goes to the same agent (SendMessage) while it is there.

- `coder`: `Task <name>. Begin with: sh .claude/scripts/py.sh .claude/scripts/lane.py brief <name>`. Later: `<the points>`; `The full checks are red: <the last lines>`; after a break: `The work may be half done: look at the working tree first.`
- `checker`: `check <name>. Attacks: <one to three>`; later: `later round: <the points that came back>`.
- `scout`: `revise the map: <what changed>`.
- Model: `coder` with `model: "opus"` where `start` prints `model opus`, and for the second try after a red run; otherwise as its file says.
