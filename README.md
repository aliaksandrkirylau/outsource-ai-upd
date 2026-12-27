# outsource-ai-upd: personal variant for a project that already exists

A Claude Code setup around your own small project that already runs: a Telegram bot, a site, a backend service. You connect the project once; the setup studies it and writes down what it found: the architecture, the conventions, the commands, what is live and what is for tests. After that you give tasks in a sentence. Each one is built, tried end to end in the running product (the browser, Telegram, the API, the data), and reported to you. Only after your yes it becomes a commit, in the project's own style and under your own name. The setup is a folder of its own: no file of it, no mention of it and no AI mark ever enters the project's repository.

## Four variants

They live on four branches, share their ideas and checks, and never merge into each other: pick one.

| Variant | Branch | For |
|---|---|---|
| Solo | `main` | One developer on a customer project: knowledge base, daily, demo, day report, two checkpoints per task |
| Team | `variant/existing-team` | One engineer in an existing team: a tracker, team repositories, a worktree per task, pull requests |
| Personal | `variant/personal` | Your own small project built from nothing in one run |
| Personal, existing (this one) | `variant/personal-existing` | Your own small project that already exists: small changes and features, each approved by you before it is committed |

## Connect a project

1. `git clone -b variant/personal-existing <this repository> <folder>`, then delete `<folder>/.git`. One folder per project.
2. Open the folder in Claude Code, choose the permission mode **Auto** (in the other modes the work stops at prompts), and type the link of the project, or the path of its folder on this machine:
   ```
   /connect https://github.com/<you>/<project>.git
   ```
3. Ten to fifteen minutes later you get one message: what the project is, what was found, and what you settle once: the branch, commit and push, the name the commits carry, the settings files, which services are live and which are for tests, the test bot and the test account, and what may be done without asking.
4. The product is started here once, and you see that it came up. From then on:
   ```
   /task the /stats command should also show yesterday's payments
   ```
   The task ends with a report: what was done, what was tested automatically, what is left for you to try, and the commit that waits. You answer yes, or with remarks.

Needed on the machine: git with your name and email set and access to the repository, Python 3.8 or newer, what the project itself needs to run (Docker, Node, a database), and for the checks in the browser and in Telegram a session with a browser (the desktop app, or Claude in Chrome) where you are signed in to the test account.

More: [guide/how-to-use.md](guide/how-to-use.md).

## How it works

```mermaid
flowchart TD
    A["/connect: a working copy in product/"] --> B["a script collects the facts in seconds"]
    B --> C["scout: reads what matters, runs the project's checks, finds out how it runs here"]
    C --> D["kb/project.md and kb/map.md"]
    D --> E{"One talk: rules, settings files, live and test, permissions"}
    E --> E2["the first start of the product here"]
    E2 --> F["/task: a sentence"]
    F --> G["the orchestrator reads the map and decides reading, risk, scenarios"]
    G --> H["one coder in product/: the change, the touched tests, one use in the running product"]
    H -- usual --> I["a look at the diff"]
    H -- high --> J["checker: confirms and attacks"]
    H -- tiny --> K
    I --> K["the end-to-end pass: browser, Telegram, API, data"]
    J --> K
    K --> L["lane.py report: full checks once, the change is fixed as reported"]
    L --> M{"The report to you: done, tested, to try by hand, risks"}
    M -- remarks --> H
    M -- yes --> N["lane.py approve and land: commit under your name, push by the rule"]
    N --> F
```

Where the time is saved, and what that costs:

| Choice | Saves | Costs |
|---|---|---|
| The project is studied once; a task reads the map, not the code | The reading round of every task | A map line that is wrong misleads until a task corrects it |
| What is live, what is for tests and what needs no question is settled once | A question at every start of the product | A service nobody could tell about counts as live and is asked for |
| The flow tries the change itself, in the running product | Most of your own testing | Ten minutes per task; a session with a browser |
| Only the scenarios the change touches | Full end-to-end runs | A break far from the change can pass |
| One coder at a time, in the one working copy | A second set of installed packages, a busy machine | Tasks given together are built in a row |
| A task that waits for your yes is put aside | Waiting for you between tasks | Two waiting tasks that change the same lines meet when the second is committed, and need one more round |
| The independent checker only for risky changes | Six minutes per usual task | A usual change gets one look, by the orchestrator |
| The full checks once per task, only when they are green and take under 120 seconds | Waiting for slow or broken suites | A break far from the change can pass |
| No test suite is added to a project without one | Writing and running it | Only money, access and data are covered by new tests |
| A limit for every command, a receipt for the full checks | Hanging commands, repeated runs | Nothing |

What is never saved: your yes before every commit, the question before anything that touches live data, money or real people, the checks for money, access, data loss and secrets, and honest reporting of what was not tried.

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
  hooks/                       the commit check: secrets, AI marks, force push, no commit in product/ outside lane.py
  scripts/                     py.sh (finds a working Python), facts.py (the cheap facts about a project), lane.py (journal, full checks, report, approval, commit, push, briefs), checks.py (receipts, time limits), setup_check.py
  settings.json                permissions and the hook
kb/                            the project card, the map and the journal (made by /connect and /task from the templates)
product/                       the working copy of your project, with its settings files (made by /connect)
local/                         logs, receipts, helper scripts; never committed
guide/                         the manual, the reasons, a deploy template for a project that has none
```

## Limits

- The setup never deploys, never connects to a server, never pays and never creates accounts. Each report names the step that is yours.
- It commits nothing without your yes for that task, and only under the git identity you have set.
- It does not sandbox: the product runs here with its own settings and the rights of your machine. What those settings reach is what the flow can reach. The card says what is live; before writing to live data, real money, messages to real people, a bulk change in an outside service or a second copy of a live bot it asks you, unless you allowed that for good.
- The files of settings are loaded by the programs and never opened as text: `.claude/settings.json` denies reading them, and no value goes into the chat or a file. Removing those lines is your own edit.
- Your other folder of the project is read at connecting and never changed.
