# outsource-ai-upd: personal variant

A Claude Code setup that turns a spec into a finished small project: one person, no customer, no team. You answer questions once, at the start. After that the run plans, codes, checks, commits and pushes on its own, and leaves you a working project in `main` with a list of the tokens and settings only you can fill in.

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
    A[Spec] --> B[planner: gaps, stack, tasks]
    B --> C{The checkpoint: your answers and the go}
    C --> D[coder: up to two tasks at once, with tests]
    D --> G[commit and push to main]
    G -- next task --> D
    G -- high risk --> F[checker: on a copy, beside the next task]
    F -- return --> D
    G -- all done --> H[at the same time: walk-through, attack, deploy files and README]
    H --> I[one round of fixes]
    I --> J[finished and pushed]
```

Where the time is saved, and what that costs:

| Choice | Saves | Costs |
|---|---|---|
| One plan for the whole project instead of a card per task | A spec round per task | Details are decided by the coder and noted as assumptions |
| One checker instead of a reviewer and a tester | Half of the checking time | One pair of eyes less per task; the final check looks at everything again |
| Only risky tasks get a check of their own, beside the next task | A wait per task | A mistake in another task is found only at the end |
| Two tasks at once when their files are apart | The wait for the shorter one | A merge now and then |
| A finished deploy template | Writing and proving the scripts | It fits one container behind nginx; more has to be added |
| A limit for every command (`checks.py limit`) | Hanging commands | Nothing |
| Style is no reason to return work | Rounds about names and structure | The code is plain, not polished |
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
  scripts/                     py.sh (finds a working Python), checks.py (receipts, time limits), plan.py (state, clocks), kb_section.py, setup_check.py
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
