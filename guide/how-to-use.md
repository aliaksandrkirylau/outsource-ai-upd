# How to use the variant for a project that already exists

## Commands

| Command | What happens |
|---|---|
| `/connect <link or path>` | Once: clones the project into `product/`, studies it, writes the card and the map, asks you to confirm the rules |
| `/connect again` | The project changed a lot outside this folder: the card and the map are brought up to date |
| `/task <what to change>` | A sentence or a few: the change is made, checked, committed and pushed by your rule |
| `/task` | Goes on after an interruption, or says that nothing is open |
| `/claude-setup <what>` | Changes the setup itself, in a separate session |

## Connecting

A link, or the path of the project's folder on this machine. Either way the project comes as a fresh clone: your own folder is only read, so your uncommitted work, your untracked files and your real `.env` are out of reach. A local project with a remote is cloned from that remote; what you have not pushed is not in the clone, and the message says how much that is. A local project without a remote is cloned from the folder, and you take the commits back with `git pull <this folder>/product <branch>`.

Then, in ten to fifteen minutes for about 5000 lines:

1. A script collects the cheap facts in seconds: size, languages, manifests, entry points, commands, tests, CI, deploy files, migrations, branches, last commits, the names of the settings. `sh .claude/scripts/py.sh .claude/scripts/facts.py` shows them at any time.
2. The scout reads what matters and writes `kb/project.md` (the card) and `kb/map.md` (the map). It installs the packages and runs the project's own checks where that is safe, with throwaway settings, and writes down how long they took and what was red.
3. You get one message and confirm the rules. Look at three things: the branch, the push rule (does a push start a deploy by itself?), and the list of fragile places. Both files are plain text: correct them whenever you see something wrong.

## A task

Write what should be different, as you would tell a colleague who knows the project: `/task after a failed payment the user should get a message with a retry button`. Several at once are fine; they are done one after another.

What happens, without further questions: the map is read, the change is made by one coder in the project's own style, the touched tests run, the change is used once for real where that is safe, a risky change is checked by a second agent, the commit is made in your style and pushed by your rule, the map is corrected. You get four to eight lines: what is different, the commit, what was checked, **what was not tried and how you can try it**, and the step that brings it to your users.

At most one question comes back, and only when your sentence can be read in two ways that give different results.

## What is never done here

- The product, a bot, a worker or a migration is never started with real settings. Do not copy your `.env` into `product/`: a task refuses to start while one is there.
- No deploy, no connection to a server, no message to real people, no paid call.
- No force push, no changed identity, no rewritten history, no touch on changes the flow did not make.

## While it runs, and after a break

- Permission mode Auto. A force push, a changed identity and reading secrets files are refused by the settings.
- `kb/tasks.md` shows every task with its status and commit. `sh .claude/scripts/py.sh .claude/scripts/lane.py status` shows what is open right now, `... lane.py times` the minutes per task.
- A usage limit or a closed window stops the work. `/task` goes on from the journal and the working tree.
- A task that fails is dropped with its reason; what it had changed is kept in a stash of `product/` (`git -C product stash list`), nothing is deleted.
- You worked on the project elsewhere and pushed: nothing to do, a task brings the branch up to date before it starts. The branch here and the remote went apart: the task stops and names the command; joining them is yours.

## Turning the balance

| You want | Change |
|---|---|
| Another push rule | `- Push:` in `kb/project.md`: `working`, `none` or `separate` (with `- Branch prefix:`) |
| More checking for a task | Say it in the task: "as high". Or add the place to §Fragile places of `kb/map.md` |
| The full checks to run, or not to | The row `Full checks` in the card's section Commands: a task runs it when it is there |
| Another budget for the full checks | `BUDGET` and `LIMIT` in `.claude/scripts/lane.py` |
| A cheaper independent check | `model: sonnet` in `.claude/agents/checker.md`: faster, finds less |
| A deploy for a project that has none | Ask for it as a task; `guide/deploy-template/` is the start, and you run `./deploy.sh` yourself |
