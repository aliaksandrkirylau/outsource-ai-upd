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
| A spec, with or without a link | Phase 1 |
| Nothing, `kb/plan.md` has `Stage: checkpoint` | Phase 1, from its first missing step |
| Nothing, `Stage: building` or `Stage: final` | §Continue |
| Nothing, `Stage: finished` | Show the state in a few lines: what works, what waits for the user, the blocked tasks |
| `change <what>` | §Change |
| Nothing and no plan | Ask for the spec file and the repository link |

Risk levels and the path of each: `CLAUDE.md` §Risk.

## Phase 1: the spec and the checkpoint

1. A look at the ground, all in one call: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; `git --version` and the tools the spec needs (Node, Docker and the like); `git config user.name` and `git config user.email` are set; with a link `git ls-remote <link>` works. A problem becomes a question of step 3.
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
4. The answers go into `kb/plan.md` §Answers and the questions leave it (`planner` revises when they change tasks). The user says "go" (or anything that clearly means it): write `Go: YYYY-MM-DD` and `Stage: building`. From here on ask nothing.
5. The repository: `git clone <link> product`. Empty: `git -C product symbolic-ref HEAD refs/heads/main`. It holds code already: the plan is made on top of it, nothing in it is deleted. Local only: `git init -b main product`.

## Phase 2: the tasks

For every task of `kb/plan.md`, top to bottom, whose `Depends on` are `done`. Do not stop between tasks; one line to the user per finished task is enough.

1. Set the task `in-progress`. Launch `coder` (brief below).
2. `normal` and `high`: `checker`, "task check".
   - `RETURN`: the points go to the same coder, then the same checker looks at the changed lines only. `small notes` in a verdict never cause a round: the coder of the next task fixes them on the way, or they go to Findings.
   - A second `RETURN`: `coder` on Opus, a fresh one, with the points and the history. A third: revert what does not work (`git -C product status`, keep the green part), set `blocked` with the reason and the next idea, go on. Tasks that depend on it become `blocked` too.
3. The full checks are green on this very code: `sh .claude/scripts/py.sh .claude/scripts/checks.py status --dir product`. No valid receipt: `coder` runs them.
4. Commit and push (§Publish). Set `done` with the commit hash. Copy the coder's assumptions and findings into `kb/plan.md`, one line each.

A task that shows a sign of `high` on the way moves up. A plan that turns out wrong: `planner` revises the tasks that are left; the user is not asked.

## Phase 3: the final check

Set `Stage: final`. The product is now judged as a whole, as the user will meet it.

1. Launch two `checker` agents at the same time:
   - "walk-through": a fresh clone in a temporary folder, only the README is followed, every scenario of the spec is gone through in the running product;
   - "attack": the whole code, hostile input, repeats, two at once, failure in the middle, secrets, what the task checks could not see.
2. The blocking points of both go to one `coder` in one list; then one `checker` confirms them. At most two rounds; what stays open is written into `NEXT-STEPS.md` under "Known problems", honestly.
3. Deploy wanted: `coder`, "deploy", then `checker`, "deploy check" (both by the `deploy` skill). Without a deploy: nothing of it is made.
4. `coder`, "handover": the README (what it is, start with one command, tests, settings), `.env.example` complete, `NEXT-STEPS.md`.
5. Full checks green, commit, push. Then prove the end state: `git -C product status -sb` is clean and not ahead, `git ls-remote origin main` shows the local `HEAD`. Set `Stage: finished`.

## The final report

In the user's language, short: what works (by scenario, in words), how to start it, what the user has to fill in and where to get each token, how to deploy, what was not checked and why, blocked tasks and known problems, the assumptions worth a look, the link to the repository. Everything in it stands in `NEXT-STEPS.md` as well.

## Publish

1. `git -C product status --porcelain`: only files of the task, nothing that looks like a secret, no build output (then `.gitignore` first).
2. `git -C product add -A`, as a call of its own, so that the commit check sees the files. Then `git -C product commit -m "<message>" && git -C product push -u origin main` (local only: without the push).
3. Refused by the commit check: fix the cause. The push fails: read the error; the remote moved ahead: `git -C product fetch origin` and `git -C product merge origin/main`, run the full checks again. No access: go on with local commits, try again after each task, and put it at the top of the final report. Never force.

## Continue

Read `kb/plan.md` (`sh .claude/scripts/py.sh .claude/scripts/plan.py status` shows stage, counts and the next task), `git -C product status -sb` and `git -C product log --oneline -5`. A task `in-progress`: its work may be half there, the brief says so. Commits not pushed: push first. Then go on with the phase of `Stage:`.

## Change

After `Stage: finished` (or for a bug the user met). One question at most, and only when two readings lead to different products. `planner` adds one to three tasks to `kb/plan.md`; then Phase 2 for them, the "walk-through" check only for what changed, `NEXT-STEPS.md` and README brought up to date, push. `Stage:` goes back to `finished`.

## Briefs

A brief names the task and the sections, never pastes file contents, and asks for no check whose result would change nothing. A later round goes to the same agent (SendMessage) while it is there.

- `coder`: `Task T-NN of kb/plan.md. Risk: <level>.` Later: `<the points>`. After an interruption: `The work may be half done: look at the working tree first.`
- `checker`: `<task check T-NN | walk-through | attack | deploy check>. Risk: <level>. Changed since <commit>.` For `high`: the one to three attacks that fit.
- `planner`: `spec check of docs/<file>. Repository: <link | none yet>. Found here: <step 1>` or `revise: <what>`.
- Model: `coder` with `model: "opus"` for `high` and after a second `RETURN`; otherwise as its file says.
