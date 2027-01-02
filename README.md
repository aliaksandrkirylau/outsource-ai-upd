# outsource-ai-upd: personal variant for a project that already exists

## 🚀 Install with one prompt

> [!IMPORTANT]
> **The prompt is here: [guide/install-prompt.md](guide/install-prompt.md)**
>
> Open Claude Code in the folder of your project, paste everything below the line of that file as one message, and answer the questions that follow. The setup lands in `.workflow/` inside the project, hidden from the project's git, and a session opens that studies the project. Nothing else is needed from you.

## What this is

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

The shortest way: open Claude Code in the folder of your project and paste the prompt of [guide/install-prompt.md](guide/install-prompt.md). It puts this setup into `.workflow/` inside the project, hidden from the project's git, checks itself and opens the session that studies the project. Nothing of the setup reaches your repository, and no folder is made beside the project.

By hand, with the setup in a folder of its own:

1. `git clone -b variant/personal-existing <this repository> <folder>`, then delete `<folder>/.git`. One folder per project.
2. Open the folder in Claude Code, choose the permission mode **Auto** (in the other modes the work stops at prompts), and type the path of the project's folder on this machine:
   ```
   /connect D:\projects\my-bot
   ```
   The work then happens in that folder itself: `product/` is only a link to it, nothing is copied or moved, and no file of this setup stands in your project. A link of a repository instead of a path (`/connect https://github.com/<you>/<project>.git`), or the word `copy` after the path, gives a separate clone in `product/`.
3. Ten to fifteen minutes later you get one message: what the project is, what was found, and what you settle once: the branch, commit and push, the name the commits carry, the settings files, which services are live and which are for tests, the test bot and the test account, and what may be done without asking.
4. The product is started here once, and you see that it came up. From then on:
   ```
   /task the /stats command should also show yesterday's payments
   ```
   The task ends with a report: what was done, what was tested (by tests and requests, and by hand in the browser or in Telegram), what is left for you to try, and the commit that waits. You answer yes, or with remarks.

Needed on the machine: git with your name and email set and access to the repository, Python 3.8 or newer, what the project itself needs to run (Docker, Node, a database), and for the checks in the browser and in Telegram a session with a browser (the desktop app, or Claude in Chrome) where you are signed in to the test account.

More: [guide/how-to-use.md](guide/how-to-use.md).

## How it works

```mermaid
flowchart TD
    A["/connect: product/ is your folder of the project"] --> B["a script collects the facts in seconds"]
    B --> C["scout: reads what matters, runs the project's checks, finds out how it runs here"]
    C --> D["kb/project.md and kb/map.md"]
    D --> E{"One talk: rules, settings files, live and test, permissions"}
    E --> E2["the first start of the product here"]
    E2 --> F["/task: a sentence"]
    F --> G["the orchestrator reads the map and decides reading, risk, scenarios"]
    G -- large --> G2{"a short agreement: what changes, what does not, the parts"}
    G2 -- yes --> H
    G --> H["one coder in product/: the change, the touched tests, requests to the running product"]
    H -- usual --> I["a look at the diff"]
    H -- high --> J["checker: confirms and attacks"]
    H -- tiny --> K
    I --> K["the final pass by hand: the feature in the browser or in Telegram"]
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
| The flow tries the change itself, in the running product: requests by the coder, then the feature by hand in the browser or in Telegram | Most of your own testing | About five minutes per task; a session with a browser |
| The walk by hand takes the main path, and only a function that fails returns the task | A second and third round of ten minutes each | A small flaw of look or wording reaches you, named in the report |
| Only the scenarios the change touches, and the nearest flow that shares the changed code | Full end-to-end runs in every task | A break far from the change passes until the next `/task walk` |
| `/task walk`: every main flow once, proposed after ten finished tasks | Finding out from your users | Ten to twenty minutes each time |
| The code is built the way a good engineer of the stack would, and tidied where a task goes through it | Patches that pile up and slow every later task | Two to five minutes per task; a larger refactoring is a task you order |
| A large task is agreed on in ten lines before the code; a usual one is not | Half an hour in the wrong direction | One message more, for large tasks only |
| One coder at a time, in the one folder of the project | A second set of installed packages, a busy machine | Tasks given together are built in a row |
| A task that waits for your yes is put aside | Waiting for you between tasks | Two waiting tasks that change the same lines meet when the second is committed, and need one more round |
| The independent checker only for what cannot be taken back or seen by trying: money, access, a migration, messages to real people, what strangers supply | Six minutes per usual task, ten to fifteen for a task at a fragile place | A usual change gets one look, by the orchestrator |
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
product/                       your project: a link to its own folder, or a clone (made by /connect); none when the setup stands inside the project
local/                         logs, receipts, helper scripts; never committed
guide/                         the manual, the reasons, a deploy template for a project that has none
```

## Limits

- The setup never deploys, never connects to a server, never pays and never creates accounts. Each report names the step that is yours.
- It commits nothing without your yes for that task, and only under the git identity you have set.
- It does not sandbox: the product runs here with its own settings and the rights of your machine. What those settings reach is what the flow can reach. The card says what is live; before writing to live data, real money, messages to real people, a bulk change in an outside service or a second copy of a live bot it asks you, unless you allowed that for good.
- The files of settings are loaded by the programs and never opened as text: `.claude/settings.json` denies reading them, and no value goes into the chat or a file. Removing those lines is your own edit.
- Connected by its path, your folder of the project is where the flow works: what you have there uncommitted is not touched, and a task does not start until the tree is clean. Connected as a clone, your other folder is only read.
- A setup that stands inside the project is hidden from git, not from other tools: an image built from the folder with `COPY . .` would carry `.workflow/` unless `.dockerignore` names it, and a linter that skips neither dot folders nor git's exclude file would walk through it. The install prompt tells you what it found.
- Before you delete this folder, take the link away: `sh .claude/scripts/py.sh .claude/scripts/lane.py unlink`, or `cmd /c rmdir product` on Windows. Some tools follow a link when they delete and would empty your project's folder.
