# outsource-ai-upd: personal variant

A Claude Code setup that turns a spec into a finished small project: one person, no customer, no team. You answer questions once, at the start. After that the run plans, builds up to four tasks at once, checks, commits and pushes on its own, and leaves you a working project in `main` with a list of the tokens and settings only you can fill in.

## Three variants

They live on three branches, share their ideas and checks, and never merge into each other: pick one.

| Variant | Branch | For |
|---|---|---|
| Solo | `main` | One developer on a customer project: knowledge base, daily, demo, day report, two checkpoints per task |
| Team | `variant/existing-team` | One engineer in an existing team: a tracker, team repositories, a worktree per task, pull requests |
| Personal (this one) | `variant/personal` | Your own small project from a spec: one checkpoint for the whole project |

## Start a project

1. `git clone -b variant/personal <this repository> <folder>`, then delete `<folder>/.git`.
2. Put the spec into `docs/`. Create an empty repository for the product and copy its link.
3. Open the folder in Claude Code, choose the permission mode **Auto** (in the other modes the run stops at prompts), and type:
   ```
   /build docs/spec.md https://github.com/<you>/<project>.git
   ```
4. Answer the questions and say "go". That is your last step until the project is finished.
5. The run stopped (a usage limit, a closed window, a restart)? Open the folder again and type `/build`: it goes on where it was.

Needed on the machine: git with your name and email set and access to the repository, Python 3.8 or newer, and what the project itself needs (Node, Docker and the like). The run checks this before the checkpoint.

More: [guide/how-to-use.md](guide/how-to-use.md).

## How it works

```mermaid
flowchart TD
    A[Spec] --> B[planner: gaps, stack, boundaries, tasks in waves]
    B --> C{The checkpoint: your answers and the go}
    C --> S[coder: the skeleton, then a short check of its boundaries]
    S --> D[up to four coders at once, each in a working copy of its own]
    S --> P[beside them: deploy files and README]
    D --> G[wave complete: full checks once on the merged code, push to main]
    G -- next wave --> D
    G --> F[checker: the merged wave on a copy, beside the next wave]
    F -- return --> D
    G -- last wave --> H[at the same time: last wave check, walk-through, deploy files and README brought up to date]
    P --> H
    H --> I[one round of fixes]
    I --> J[finished and pushed]
```

Where the time is saved, and what that costs:

| Choice | Saves | Costs |
|---|---|---|
| One plan for the whole project instead of a card per task | A spec round per task | Details are decided by the coder and noted as assumptions |
| One checker instead of a reviewer and a tester | Half of the checking time | One pair of eyes less per task; the walk-through at the end goes through everything again |
| The skeleton first, then up to four tasks at once, each in a working copy of its own | Most of the time a chain of tasks takes | The usage limit is spent faster and the computer is busier; a mistake in the skeleton or in a boundary costs every task behind it; mistakes at the seams show when the copies are merged |
| Each merged wave is checked once, beside the next wave | A check and a wait per task | A mistake is found one wave later, and its fix lands on top of newer work |
| A coder runs the tests of its module; the full checks run once per wave, on the merged code | A full run per task and per working copy | A break in another module shows at the end of the wave, not at once |
| Tests for the main scenario, money, access and data, not for everything | Writing and running them | An edge case can pass unnoticed |
| Deploy files and README are written beside the tasks | The last ten minutes | They are brought up to date at the end |
| One script for the routine (`lane.py`), one call that tells an agent all it needs | Ten steps of the orchestrator per task, the reading round of every agent | One more script that has to be right |
| A finished deploy template | Writing and proving the scripts | It fits one container behind nginx; more has to be added |
| A limit for every command (`checks.py limit`) | Hanging commands | Nothing |
| Style is no reason to return work | Rounds about names and structure | The code is plain, not polished |
| A table of the spec's features and their tasks, compared by a script (`plan.py check`) | Finding a forgotten feature after the run | One more table for the planner |
| A receipt for the full checks (`checks.py`) | Repeated test runs on the same code | Nothing |

What is never saved: checks for access, data loss, money and secrets, the final check in a fresh clone, honest reporting of what was not checked.

## What is inside

```
CLAUDE.md                      rules of the run; nothing to fill in
.claude/
  skills/build/                the whole flow
  skills/deploy/               rules for deploy.sh and how it is proved
  skills/claude-setup/         changing this setup
  skills/verification-before-completion/, systematic-debugging/
  agents/                      planner, coder, checker
  hooks/                       the commit check: secrets, AI marks, force push
  scripts/                     py.sh (finds a working Python), lane.py (working copies, commits, full checks, push, briefs), plan.py (state, waves, clocks), checks.py (receipts, time limits), kb_section.py, setup_check.py
  settings.json                permissions and the hook
docs/                          your spec, as you wrote it
kb/plan.md                     the state of the run (made by /build from kb/plan.template.md)
product/                       the repository of your project (made by /build)
guide/                         the manual, server-info.sh, deploy-template/, the template of product/CLAUDE.md
```

## Limits

- The run never deploys, never connects to a server, never pays and never creates accounts. It prepares; you start.
- `deploy.sh` comes from a template that was run against a throwaway server; your image is built and started here. The real server is seen for the first time when you start `./deploy.sh --check`.
- It does not sandbox: tests run the product's code with the rights of your machine. Keep no session with wide rights (a cloud admin profile, a production database) signed in meanwhile.
