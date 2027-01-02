# How to use the personal variant

## Commands

| Command | What happens |
|---|---|
| `/build docs/spec.md <link>` | Checks the spec, asks once, builds everything, pushes |
| `/build` | Goes on after an interruption; on a finished project shows what works and what waits for you |
| `/build change <what>` | A new wish or a bug: planned, built, checked and pushed the same way |
| `/claude-setup <what>` | Changes the setup itself, in a separate session |

## A good spec

The run asks about what is missing, so nothing here is a must. It goes faster and closer to your idea when the spec says:
- for whom it is and the one scenario that must work (it is built first);
- the features, and what is explicitly not wanted;
- where the data comes from and what must never be lost;
- who signs in, if anybody;
- outside services, and which plan of them you use;
- where it will run: only on your machine, a server, a platform;
- the look, if you care: a reference, a language.

## The checkpoint

One message: what will be built, the questions with recommended answers, what is assumed without asking, the repository, the deploy, the tasks. Correct anything there: after the "go" you are not asked again. What the run decides later stands in `kb/plan.md` under Assumptions, and the important ones in the final report.

A server that already runs something: the run asks you to start this on your machine and to paste the output. It only reads and prints no secrets.

```
ssh <user>@<host> 'sh -s' < guide/server-info.sh
```

## While it runs

- Permission mode Auto. The run keeps to its folder and to the one repository; a force push, a changed identity and reading secrets files are refused by the settings.
- The skeleton is built first; after it up to four tasks at once, each in a folder of its own under `local/work/`. Expect the usage limit to go faster and the machine to be busy.
- `kb/plan.md` shows the stage, every task and every wave, and under Coverage which task builds which feature of your spec and how it did in the final walk-through. Each finished task is a commit in `main`, pushed when its wave is complete and the full checks are green, so a problem can be traced to its commit.
- `sh .claude/scripts/py.sh .claude/scripts/lane.py status` shows what is in work right now.
- `sh .claude/scripts/py.sh .claude/scripts/plan.py times` shows how long each step took.
- A usage limit or a closed window stops it. `/build` continues from the plan and the folders; nothing is lost but the steps that were running.
- A task that fails three times is marked `blocked` with the reason, and the rest is built.

## At the end

`product/NEXT-STEPS.md` holds what is left for you: tokens and settings with the place to get each one, how to start, how to deploy, what was not checked and why, known problems.

Deploy, when the plan has one:

```
cp deploy.env.example deploy.env    # fill it in
./deploy.sh --check                 # changes nothing, names every problem
./deploy.sh                         # deploys; the previous version comes back when the health check fails
./deploy.sh --rollback              # back by hand
```

## Turning the balance

| You want | Change |
|---|---|
| More checking | `Risk` of the tasks at the checkpoint: say "T-03 as high", the check of its wave then attacks it; or the table in `CLAUDE.md` §Risk |
| Fewer tasks at once (slower, easier on the usage limit) | `TOGETHER = 2` in `.claude/scripts/plan.py`; 1 is one after the other |
| Another budget for the full checks | `BUDGET` and `LIMIT` in `.claude/scripts/lane.py` |
| More speed | `model: sonnet` in `.claude/agents/checker.md`: faster and cheaper, finds less |
| When an agent compacts its context | `autoCompactWindow:` in `.claude/agents/*.md`, in tokens, at least 100000 (Claude Code 2.1.296 or later). It is a threshold, not a hard limit; too low, and the agent compacts again and again and loses details |
| Other time limits | The headings of `.claude/agents/checker.md` |
