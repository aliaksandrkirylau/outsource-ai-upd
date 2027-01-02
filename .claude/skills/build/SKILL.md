---
name: build
description: >-
  Builds a whole personal project from a spec: checks the spec, asks the user everything
  at one checkpoint, then builds the skeleton and after it up to four tasks at once, checks
  each wave beside the next one, commits and pushes without the user, runs a final check,
  prepares the deploy and leaves a list of what the user must fill in. Continues an
  interrupted run. Started only by typing /build.
argument-hint: "[<spec file> <repository link> | change <what>]"
disable-model-invocation: true
---

# /build: from the spec to the finished product

You are the orchestrator, in the main session. You decide, brief and keep `kb/plan.md`; you write no product code. Long files and code are for the agents: keep only conclusions in your context.

Argument: `$ARGUMENTS`

| Argument | Do |
|---|---|
| A spec, with or without a link, no `kb/plan.md` yet | Phase 1 |
| The same, but `kb/plan.md` is there | Its `Stage:` decides, as in the rows below. A new start only when the user says so; then `kb/plan.md` and `product/` are moved to `local/old-<date>/`, never deleted |
| Nothing, `kb/plan.md` has `Stage: checkpoint` | Phase 1, from its first missing step |
| Nothing, `Stage: building` or `Stage: final` | §Continue |
| Nothing, `Stage: finished` | Show the state in a few lines: what works, what waits for the user, the blocked tasks |
| `change <what>` | §Change |
| Nothing and no plan | Ask for the spec file and the repository link |

Risk levels and the path of each: `CLAUDE.md` §Risk.

## Phase 1: the spec and the checkpoint

1. A look at the ground, all in one call: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; `git --version` and the tools the spec needs (`uv` for Python, Node, Docker and the like); `git config user.name` and `git config user.email` are set. A problem becomes a question of step 3.
   With a link: §Repository now, so that the planner sees the code that is there.
2. Launch `planner`: "spec check", with the spec's path, the repository link and what step 1 found. It writes `kb/plan.md` as a draft (`Stage: checkpoint`) and returns the gaps, the plan and its waves in short form.
3. **The checkpoint, the only one.** One message to the user, in their language:
   - what will be built, in 3 to 5 lines, with the stack and the main scenario; what of the spec will not be built, with the reason (§Coverage of the plan);
   - the questions that are really open: only those whose answer changes the product or that nobody can guess, each with a recommended answer. Four at a time through AskUserQuestion, the most important first; no open question: say so;
   - what will be assumed without asking (one line each);
   - the repository: without a link, ask for one (an empty repository made by the user) or offer to work locally only;
   - deploy: none, or where and how. With a server: ask the user to run `guide/server-info.sh` there and to paste the output, unless the spec already says what runs on it;
   - what the user should switch on or install before the "go" (for example Docker Desktop), and what cannot be checked without it;
   - tokens and accounts that will be needed later (names only: the user fills them in at the end);
   - the tasks by wave, one line each, and that the run then goes on alone, in the Auto permission mode, until everything is pushed.
   Ask for the "go".
4. The answers go into `kb/plan.md` at once: §Answers, facts about the server or platform (the pasted output too) into §Deploy, `Repository:` as the link or `local only`; the questions leave it. `planner` revises when an answer differs from the recommended one or names a deploy. A link that comes only now: §Repository, before the "go"; no write access: tell the user now.
5. The user says "go" (or anything that clearly means it): write `Go: YYYY-MM-DD` and `Stage: building`. From here on ask nothing.

### Repository

- `git clone <link> product`. Reading proves no right to push: `gh repo view <link> --json viewerPermission` must say `WRITE` or more (without `gh`: `git -C product push --dry-run origin HEAD:refs/heads/main`, once there is a commit). No write access: the user has to give it to this machine's account; it is the first point of the checkpoint.
- Empty: `git -C product symbolic-ref HEAD refs/heads/main`. Code is there: the plan is made on top of it, nothing in it is deleted. Its default branch is not `main`: a question of the checkpoint.
- Local only: `git init -b main product`. A remote is added later by the user; `NEXT-STEPS.md` holds the two commands.

## Phase 2: the waves

Wave 1 is the first task, the skeleton. Every other task rests on it and on §Boundaries of the plan, so the tasks behind it run side by side, up to four at once.

The routine is one script, `L="sh .claude/scripts/py.sh .claude/scripts/lane.py"`. It makes the folders, commits, brings a finished lane into `product/`, runs the full checks, pushes, and writes status, waves and clocks into `kb/plan.md`; before each commit and push it asks the commit check itself. Every coder works in a lane, a working copy under `local/work/<name>`; `product/` only receives finished lanes (the first task of an empty repository works in `product/` itself). You type no git command in this phase. Every call ends with what can start now. Do not stop between tasks; one line to the user per wave is enough.

1. **The skeleton, alone.** `$L open`, one `coder`. Back green: `$L land T-01 -m "<message>"`, `$L close`, then `checker`, "wave check 1": the only check that anything waits for. `OK`: `$L verdict 1 ok`. `RETURN`: as in step 5; nothing else starts before its ok.
2. **Open everything that can start.** `$L open` makes a lane for every task that can start now and prints one line each. Launch one `coder` per line, all in one message. The first time also `$L open ship` and a `coder`, "ship": it writes the deploy files and the README beside the waves and counts as none of the four.
3. **A coder is back, green.** `$L land <name> -m "<message>"`, then step 2 again at once: what rested on this task can start. Its assumptions, findings and `README:` lines go into `kb/plan.md`, one line each; a boundary it changed goes into §Boundaries and to the coders in work that use it (SendMessage). The answers of `land`:
   - exit code 3, a conflict: the lane now holds `main` with conflict marks in the files it names. The same coder resolves them and runs its tests, then the same call again. The other lanes go on;
   - exit code 5, the commit check said no: fix the cause (the message, a secret in a file), then the same call;
   - exit code 6, busy: `close` is running; the same call again when it has ended.
4. **A wave is complete** (`land` says so): `$L close`, with a timeout of 330 seconds. Green: `main` is pushed and the folder of the wave check stands. Launch `checker`, "wave check N", and go on with step 2 without waiting for it.
   - Red: nothing is pushed. `$L open fix-N`, one `coder` with the output, `land`, `close` again. The lanes in work go on.
   - Exit code 4, the push failed: the commits stay local and the run goes on. The remote moved ahead: `git -C product fetch origin` and `git -C product merge origin/main` as commands of their own, then `close`. No access: every later `close` tries again, and it stands at the top of the final report. Never force.
5. **The verdict of a wave check.** `OK`: `$L verdict N ok`; small notes go to the next coder or to Findings, never into a round of their own. `RETURN`: `$L verdict N returned`, `$L open fix-N`, a new `coder` with the points (never SendMessage to the one that built it); its `land` names the later round for the same checker, which looks at the changed lines only.
6. **Red, or returned twice.** A coder that reports red: a fresh `coder` on Opus in the same lane, with the points and the history. Red again, or a second `RETURN` that still holds: `coder`, "take out": it removes what does not work by editing the files, until its tests are green. Then `$L land T-NN -m "<message>" --blocked` (after a wave check also `$L verdict N known`), the reason and the next idea in the task's section, and `plan.py set T-MM blocked` for the tasks that depend on it. Each round is a line in the task's section: `- Returned: <count>, <the points in a few words>`.

A task that shows a sign of `high` on the way gets `high` in the table: its wave check then attacks it. A plan that turns out wrong: `planner` revises the tasks that are left; the user is not asked. Phase 3 begins when no task is todo or in work.

### What is checked when

| Check | When | Time | Never |
|---|---|---|---|
| A coder's own tests | Once at the end of its task, in its lane; one test file while working | Budget 20 s, limit 120 s | The full checks, except by the skeleton, which makes them |
| Full checks | By `close` only, on the merged code: once per wave and once after the final fixes. Five runs in a project of 12 tasks and 4 waves, one more per round of fixes | Budget 60 s, limit 300 s | On code that has a green receipt; in a lane |
| Wave check 1 | After the skeleton; waited for | 3 minutes | The full checks |
| Wave check N | Beside the next wave; nobody waits | 8 minutes, a later round 2 | The full checks; an attack an earlier wave check ran |
| Last wave check, walk-through, deploy check | Phase 3, at the same time | 10 minutes each | The same |

A check whose time is over gives its verdict and lists `Not checked`. The full checks over 60 seconds: one line under Findings and a note to the next coder to make the slowest tests fast (parallel, no live waiting, smaller data). Still over 120 at the next `close`: one `coder` in a lane does only that. At 300 they are stopped, which counts as red.

## Phase 3: the final check

Set `Stage: final`. No wave is checked twice: what is left is the last wave, the seams of the whole and the product as the user will meet it. After each step write one line under §Final check of `kb/plan.md`: `<step>: done` and the points that are open. A new session goes on from there; a step that is done is not repeated.

1. `$L close` for the last wave and `$L open ship`, then at the same time, in one message (`plan.py start` a clock for the walk-through):
   - `checker`, "wave check N, last": the last wave, then the whole: the seams between the modules, secrets, the history, what happens without each token;
   - `checker`, "walk-through": a fresh clone in a temporary folder, only the README is followed, every scenario of the spec is gone through in the running product;
   - `coder`, "ship, bring up to date": README, `.env.example`, `NEXT-STEPS.md` and the deploy files as the product is now.
2. All three are back: `$L land ship -m "<message>"`. The word of the walk-through for each feature goes into §Coverage of `kb/plan.md`; `missing` and `partial` are blocking points, `differs` is one when no answer and no assumption covers the difference. The blocking points of the two checkers and what they say about the README go to one new `coder` in `$L open fix-N`, in one list, with the small notes that take minutes; `land`, `close`. Then the checker that found them confirms the changed lines. At most two rounds; a fixed feature gets its new word; what stays open is written into `NEXT-STEPS.md` under "Known problems", honestly, with `$L verdict N known`, and so is every feature that is not `works`. No blocking point: no confirming round, `$L verdict N ok`.
3. A deploy whose scripts are not from the template, or whose `deploy/server.sh` was changed: `checker`, "deploy check", beside step 2. The template unchanged: the coder's own proof of the image is enough.
4. Prove the end state: `$L close` once more (a green receipt is not run again), `$L status` shows no lane, no check folder and nothing left to push, `git -C product ls-remote origin main` shows the local `HEAD` (local only: the clean tree is enough). Set `Stage: finished`; `plan.py check` and `plan.py times`.

## The final report

In the user's language, short: what works (by feature of §Coverage, in words), what works partly, differs or was not built, how to start it, what the user has to fill in and where to get each token, how to deploy, what was not checked and why, blocked tasks and known problems, the assumptions worth a look, the link to the repository, and how long it took: the total and the three longest steps of `plan.py times`. Everything in it stands in `NEXT-STEPS.md` as well.

## Continue

`$L status` shows what is half done: the stage and the waves, every lane with its state, the check folders, the commits not pushed. `product/` is missing: §Repository first. Then, all that applies, in one message:
- a lane with changes or a conflict: a `coder` for it, with `The work may be half done: look at the working tree first.`; a lane that is committed and waits: `land`;
- a task in work without a folder: `$L open T-NN`, then its coder;
- a wave check that is pending or returned: `$L verdict N pending` makes its folder again, then the checker;
- a wave that is complete and not closed, or commits not pushed: `$L close`.

Then go on with the phase of `Stage:`, in Phase 3 after the last line of §Final check.

## Change

After `Stage: finished` (or for a bug the user met). One question at most, and only when two readings lead to different products. `planner` adds one to three tasks that rest on the skeleton to `kb/plan.md`, brings §Boundaries up to date, gives the wish a row in §Coverage, empties the walk-through cell of each feature the change touches, and empties §Final check; set `Stage: building`, so that a break can be continued. Then Phase 2 from step 2 for them, and Phase 3 with the walk-through only for what changed and "ship, bring up to date" when the change concerns the deploy, a setting or the usage. `Stage:` goes back to `finished`. A deploy that is asked for only now: questions about the server are allowed, §Deploy is filled, and the `ship` lane runs for the deploy alone.

## Briefs

A brief is one or two lines: the agent gets everything else from `$L brief <name>`, its first command. Never paste file contents, never ask for a check whose result would change nothing. A `fix-N` lane always gets a new `coder`: the points and the code are enough, and the context of the first attempt stays behind. Every other later round (a conflict, the checker on the changed lines) goes to the same agent (SendMessage) while it is there; a change of the model needs a new one.

- `coder`: `Task T-NN. Begin with: sh .claude/scripts/py.sh .claude/scripts/lane.py brief T-NN`. Other lanes the same way: `ship`; `ship, bring up to date`; `fix-N: <the points>`. Later: `<the points>`; `resolve the conflict marks in <files>`; `take out T-NN: <what does not work>`. After an interruption: `The work may be half done: look at the working tree first.`
- `checker`: `wave check N`, with `last` or `later round, changed since <commit>` where `close` or `land` says so, and for each `high` task of the wave the one to three attacks that fit; `walk-through`; `deploy check`. Each wave check begins with `brief wave N`.
- `planner`: `spec check of docs/<file>. Repository: <link | none yet>. Found here: <step 1>` or `revise: <what>`.
- Model: `coder` with `model: "opus"` where `open` prints `model opus` (the skeleton, a `high` task, a fix) and for a deploy that the template does not cover; otherwise as its file says.
