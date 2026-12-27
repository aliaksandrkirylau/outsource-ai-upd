---
name: build
description: >-
  Builds a whole personal project from a spec: checks the spec, asks the user everything
  at one checkpoint, then plans, codes, checks, commits and pushes task by task without
  the user, runs a final check of the whole product, prepares the deploy and leaves a list
  of what the user must fill in. Continues an interrupted run. Started only by typing /build.
argument-hint: "[<spec file> <repository link> | change <what>]"
disable-model-invocation: true
---

# /build: from the spec to the finished product

You are the orchestrator, in the main session. You decide, brief, commit and keep `kb/plan.md`; you write no product code. Long files and code are for the agents: keep only conclusions in your context.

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
2. Launch `planner`: "spec check", with the spec's path, the repository link and what step 1 found. It writes `kb/plan.md` as a draft (`Stage: checkpoint`) and returns the gaps and the plan in short form.
3. **The checkpoint, the only one.** One message to the user, in their language:
   - what will be built, in 3 to 5 lines, with the stack and the main scenario;
   - the questions that are really open: only those whose answer changes the product or that nobody can guess, each with a recommended answer. Four at a time through AskUserQuestion, the most important first; no open question: say so;
   - what will be assumed without asking (one line each);
   - the repository: without a link, ask for one (an empty repository made by the user) or offer to work locally only;
   - deploy: none, or where and how. With a server: ask the user to run `guide/server-info.sh` there and to paste the output, unless the spec already says what runs on it;
   - what the user should switch on or install before the "go" (for example Docker Desktop), and what cannot be checked without it;
   - tokens and accounts that will be needed later (names only: the user fills them in at the end);
   - the tasks, one line each, and that the run then goes on alone, in the Auto permission mode, until everything is pushed.
   Ask for the "go".
4. The answers go into `kb/plan.md` at once: §Answers, facts about the server or platform (the pasted output too) into §Deploy, `Repository:` as the link or `local only`; the questions leave it. `planner` revises when an answer differs from the recommended one or names a deploy. A link that comes only now: §Repository, before the "go"; no write access: tell the user now.
5. The user says "go" (or anything that clearly means it): write `Go: YYYY-MM-DD` and `Stage: building`. From here on ask nothing.

### Repository

- `git clone <link> product`. Reading proves no right to push: `gh repo view <link> --json viewerPermission` must say `WRITE` or more (without `gh`: `git -C product push --dry-run origin HEAD:refs/heads/main`, once there is a commit). No write access: the user has to give it to this machine's account; it is the first point of the checkpoint.
- Empty: `git -C product symbolic-ref HEAD refs/heads/main`. Code is there: the plan is made on top of it, nothing in it is deleted. Its default branch is not `main`: a question of the checkpoint.
- Local only: `git init -b main product`. A remote is added later by the user; `NEXT-STEPS.md` holds the two commands.

## Phase 2: the tasks

Status, commits and clocks are written by `plan.py`, never by hand: `sh .claude/scripts/py.sh .claude/scripts/plan.py` with `set T-NN in-progress`, `set T-NN done <commit>`, `verdict T-NN ok`, `start "<step>"`, `stop "<step>"`. Each prints what can start now. Do not stop between tasks; one line to the user per finished task is enough.

1. **Start everything that can start.** Up to two tasks at the same time, those `plan.py` lists under `can start now`. The first works in `product/`. The second, while the first is still in work, gets a folder of its own:
   `git -C product worktree add -b work-T-NN ../local/work/T-NN main`. Launch both `coder` agents in one message. Only one task can start: one coder; nothing is started just to fill the place.
2. **A coder is back, green.** `checks.py status --dir <its folder>` shows a valid receipt; none: run the full checks once yourself, with the command of `product/CLAUDE.md` §Commands (`checks.py run --kind full --dir <folder> -- "<command>"`).
   - In `product/`: §Publish, then `set T-NN done <commit>`.
   - In `local/work/T-NN`: commit there (the two calls of §Publish without the push, with `-C local/work/T-NN`). When `product/` has no task in work: `git -C product cherry-pick work-T-NN`, the full checks in `product/`, push, `set T-NN done <commit>`, then `git -C product worktree remove --force ../local/work/T-NN` and `git -C product branch -D work-T-NN`. A conflict, or red after it: `git -C product cherry-pick --abort` for the conflict, then the same coder brings the change into `product/` by hand.
   - Copy its assumptions and findings into `kb/plan.md`, one line each. Then step 1 again, at once.
3. **`high`: the check runs beside the next task.** `git -C product worktree add --detach ../local/check/T-NN <commit>`, launch `checker`, "task check", for that folder, go on with step 1 without waiting. Its verdict:
   - `OK`: `verdict T-NN ok`; small notes go to the next coder or to Findings, never into a round of their own.
   - `RETURN`: `verdict T-NN returned`; a `coder` on Opus fixes the points in `product/` as soon as no task is in work there, before the next one starts; §Publish as a commit of its own; the same checker looks at the changed lines only.
   - Remove the folder after the verdict: `git -C product worktree remove --force ../local/check/T-NN`.
4. **Red, or returned twice.** A coder that reports red: a fresh `coder` on Opus with the points and the history. Red again, or a second `RETURN` that still holds: `coder`, "take out": it removes what does not work by editing the files, until the full checks are green. The part that works is committed; the task becomes `blocked` with the reason and the next idea, the tasks that depend on it too. Each round is a line in the task's section: `- Returned: <count>, <the points in a few words>`.

A task that shows a sign of `high` on the way moves up. A plan that turns out wrong: `planner` revises the tasks that are left; the user is not asked. Phase 3 begins when no task is left and no check is open.

## Phase 3: the final check

Set `Stage: final`. The product is now judged as a whole, as the user will meet it. After each step write one line under §Final check of `kb/plan.md`: `<step>: done` and the points that are open. A new session goes on from there; a step that is done is not repeated.

1. Launch at the same time, in one message (`start` a clock for each):
   - `checker` "walk-through": a fresh clone in a temporary folder, only the README is followed, every scenario of the spec is gone through in the running product;
   - `checker` "attack", in `git -C product worktree add --detach ../local/check/attack HEAD`: the whole code, hostile input, repeats, two at once, failure in the middle, secrets;
   - `coder` "finish", in `product/`: the deploy files when a deploy is wanted (by the `deploy` skill, from the template), README, `.env.example`, `NEXT-STEPS.md`.
2. All three are back: full checks, §Publish. The blocking points of the two checkers and what they say about the README go to one `coder` in one list, with the small notes that take minutes. Then the checker that found them confirms the changed lines, §Publish. At most two rounds; what stays open is written into `NEXT-STEPS.md` under "Known problems", honestly. No blocking point: no confirming round.
3. A deploy whose scripts are not from the template, or whose `deploy/server.sh` was changed: `checker`, "deploy check", beside step 2. The template unchanged: the coder's own proof of the image is enough.
4. Prove the end state: full checks green, `git -C product status -sb` clean and not ahead, `git -C product ls-remote origin main` shows the local `HEAD` (local only: the clean tree is enough), `git -C product worktree list` shows one folder. Set `Stage: finished`; `plan.py check` and `plan.py times`.

## The final report

In the user's language, short: what works (by scenario, in words), how to start it, what the user has to fill in and where to get each token, how to deploy, what was not checked and why, blocked tasks and known problems, the assumptions worth a look, the link to the repository, and how long it took: the total and the three longest steps of `plan.py times`. Everything in it stands in `NEXT-STEPS.md` as well.

## Publish

1. `git -C product status --porcelain`: only files of the task, nothing that looks like a secret, no build output (then `.gitignore` first).
2. `git -C product add -A`, as a call of its own, so that the commit check sees the files. Then `git -C product commit -m "<message>" && git -C product push -u origin main` (local only: without the push).
3. Refused by the commit check: fix the cause. The push fails: read the error; the remote moved ahead: `git -C product fetch origin` and `git -C product merge origin/main`, run the full checks again. No access: go on with local commits, try again after each task, and put it at the top of the final report. Never force.

## Continue

Read `kb/plan.md` (`sh .claude/scripts/py.sh .claude/scripts/plan.py status` shows stage, counts, what is in work and which checks are open), `git -C product status -sb`, `git -C product log --oneline -5` and `git -C product worktree list`. `product/` is missing: §Repository first. A task `in-progress`: its work may be half there, in `product/` or in `local/work/T-NN`, the brief says so. An open check starts again; an old folder under `local/check/` is removed first. Changes in the tree during the final phase are fixes in work: the full checks, then §Publish. Commits not pushed: `git -C product push -u origin main`. Then go on with the phase of `Stage:`, in Phase 3 after the last line of §Final check.

## Change

After `Stage: finished` (or for a bug the user met). One question at most, and only when two readings lead to different products. `planner` adds one to three tasks to `kb/plan.md` and empties §Final check; set `Stage: building`, so that a break can be continued. Then Phase 2 for them; `Stage: final` with the "walk-through" only for what changed, "finish" when the change concerns the deploy, a setting or the usage, §Publish. `Stage:` goes back to `finished`. A deploy that is asked for only now: questions about the server are allowed, §Deploy is filled, and the "finish" of Phase 3 runs for the deploy alone.

## Briefs

A brief names the task and the sections, never pastes file contents, and asks for no check whose result would change nothing. A later round goes to the same agent (SendMessage) while it is there; a change of the model needs a new one.

- `coder`: `Task T-NN of kb/plan.md. Risk: <level>. Folder: <product | local/work/T-NN>.` With a second task in work: `Beside you: T-MM in <folder>; use port <number>.` Later: `<the points>`; `take out T-NN: <what does not work>`; `finish`. After an interruption: `The work may be half done: look at the working tree first.`
- `checker`: `<task check T-NN | walk-through | attack | deploy check>. Folder: <folder>. Changed since <commit>.` For a task check: the one to three attacks that fit.
- `planner`: `spec check of docs/<file>. Repository: <link | none yet>. Found here: <step 1>` or `revise: <what>`.
- Model: `coder` with `model: "opus"` for `high`, for fixes and for a deploy that the template does not cover; otherwise as its file says.
