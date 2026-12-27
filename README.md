# outsource-ai-upd: personal variant for a project that already exists

A Claude Code setup around your own small project that already runs: a Telegram bot, a site, a backend service. You connect the project once; the setup studies it and writes down what it found: the architecture, the conventions, the commands, the risks. After that you give tasks in a sentence, and each one ends as a commit in the project's own style. The setup is a folder of its own: no file of it, no mention of it and no AI mark ever enters the project's repository.

## Four variants

They live on four branches, share their ideas and checks, and never merge into each other: pick one.

| Variant | Branch | For |
|---|---|---|
| Solo | `main` | One developer on a customer project: knowledge base, daily, demo, day report, two checkpoints per task |
| Team | `variant/existing-team` | One engineer in an existing team: a tracker, team repositories, a worktree per task, pull requests |
| Personal | `variant/personal` | Your own small project built from nothing in one run |
| Personal, existing (this one) | `variant/personal-existing` | Your own small project that already exists: small changes and features, one confirmation for the whole project |

## Connect a project

1. `git clone -b variant/personal-existing <this repository> <folder>`, then delete `<folder>/.git`. One folder per project.
2. Open the folder in Claude Code, choose the permission mode **Auto** (in the other modes the work stops at prompts), and type the link of the project, or the path of its folder on this machine:
   ```
   /connect https://github.com/<you>/<project>.git
   ```
3. Ten to fifteen minutes later you get one message: what the project is, what was found, the few open points, and the working rules to confirm (the branch, commit and push, how the checks run). Correct what is wrong and say yes.
4. From then on:
   ```
   /task the /stats command should also show yesterday's payments
   ```

Needed on the machine: git with your name and email set and access to the repository, Python 3.8 or newer, and what the project itself needs for its tests.

More: [guide/how-to-use.md](guide/how-to-use.md).

## How it works

```mermaid
flowchart TD
    A[/connect: a fresh clone in product/] --> B[a script collects the facts in seconds]
    B --> C[scout: reads what matters, runs the project's checks where that is safe]
    C --> D[kb/project.md and kb/map.md]
    D --> E{One message: what was found, the rules to confirm}
    E --> F[/task: a sentence]
    F --> G[the orchestrator reads the map and decides reading, risk and size]
    G --> H[one coder in product/: the change, the touched tests, one real use]
    H -- tiny --> L
    H -- usual --> I[a look at the diff]
    H -- high --> J[checker: confirms and attacks]
    I --> L[lane.py land: full checks once, commit, push by the rule]
    J --> L
    L --> M[the map is brought up to date, a short report]
    M --> F
```

Where the time is saved, and what that costs:

| Choice | Saves | Costs |
|---|---|---|
| The project is studied once; a task reads the map, not the code | The reading round of every task | A map line that is wrong misleads until a task corrects it |
| One confirmation at connecting, then none | A stop per task | Details are decided without you and written down as assumed |
| One coder at a time, in the one clone | A second set of installed packages, a busy machine | Tasks given together are done in a row |
| A tiny change skips the review and the full checks | Most of the time of a one-line task | A mistake in it shows only when you use the product |
| The independent checker only for risky changes | Six minutes per usual task | A usual change gets one look, by the orchestrator |
| The full checks once per task, only when they are green and take under 120 seconds | Waiting for slow or broken suites | A break far from the change can pass |
| No test suite is added to a project without one | Writing and running it | Only money, access and data are covered by new tests |
| Nothing is started against real services | A broken bot, a wrong payment | What only the real service shows is left for you to try, with the steps |
| A limit for every command, a receipt for the full checks | Hanging commands, repeated runs | Nothing |

What is never saved: the checks for money, access, data loss and secrets, and honest reporting of what was not tried.

## What is inside

```
CLAUDE.md                      rules of the work; nothing to fill in
.claude/
  skills/connect/              connecting a project
  skills/task/                 the daily flow
  skills/deploy/               tasks that touch the deploy files
  skills/claude-setup/         changing this setup
  skills/verification-before-completion/, systematic-debugging/
  agents/                      scout, coder, checker
  hooks/                       the commit check: secrets, AI marks, force push
  scripts/                     py.sh (finds a working Python), facts.py (the cheap facts about a project), lane.py (journal, full checks, commit, push, briefs), checks.py (receipts, time limits), setup_check.py
  settings.json                permissions and the hook
kb/                            the project card, the map and the journal (made by /connect and /task from the templates)
product/                       the clone of your project (made by /connect)
local/                         throwaway settings, logs, receipts; never committed
guide/                         the manual, the reasons, a deploy template for a project that has none
```

## Limits

- The setup never deploys, never connects to a server, never pays and never creates accounts. Each report ends with the step that is yours.
- It works in a clone. Your own folder of the project is read at connecting and never changed; you take the commits from the remote, or from the clone when the project has none.
- It does not sandbox: tests run the project's code with the rights of your machine. The clone has no real settings; keep it that way, and keep no session with wide rights (a cloud admin profile, a production database) signed in meanwhile.
