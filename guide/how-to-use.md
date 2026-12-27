# How to use the variant for a project that already exists

## Commands

| Command | What happens |
|---|---|
| `/connect <link or path>` | Once: brings a working copy of the project into `product/`, studies it, writes the card and the map, settles the rules with you, starts the product here once |
| `/connect again` | The project changed a lot outside this folder: the card and the map are brought up to date |
| `/task <what to change>` | A sentence or a few: the change is made, tried end to end and reported. It is committed after your yes |
| `/task` | Goes on after an interruption; shows what waits for your yes |
| `/claude-setup <what>` | Changes the setup itself, in a separate session |

## Connecting

A link, or the path of the project's folder on this machine. The project comes as a clone into `product/`; your other folder is only read. A local project with a remote is cloned from that remote; what you have not pushed is not in the clone, and the message says how much that is. A local project without a remote is cloned from the folder, and you take the commits back with `git pull <this folder>/product <branch>`. You can also put your working folder at `product/` yourself and type `/connect` without an argument: it is then used as it stands.

Then, in ten to fifteen minutes for about 5000 lines:

1. A script collects the cheap facts in seconds: size, languages, manifests, entry points, commands, tests, CI, deploy files, migrations, branches, last commits, the names of the settings. `sh .claude/scripts/py.sh .claude/scripts/facts.py` shows them at any time.
2. The scout reads what matters and writes `kb/project.md` (the card) and `kb/map.md` (the map). It installs the packages, runs the project's own checks and finds out how the product is started here.
3. You get one message and settle, once:
   - the branch, the push rule (does a push start a deploy by itself?), the commit style, and the name and email the commits will carry;
   - the settings files: `.env` and the like are copied from your folder into `product/` after your yes, or you put them there;
   - for every service, whether the settings point to the real thing or to a test one: the database, the bot token, payments, mail;
   - what there is for the checks: a test bot, a test account, a test database, and whether you are signed in to Telegram Web in the browser of the session;
   - what the flow may do without asking, and what it asks every time.
4. The product is started here once, looked at, and stopped. Both files are plain text: correct them whenever you see something wrong.

A bot whose only token is the live one cannot be tried in Telegram without stopping the live copy. Make a second bot at BotFather and put its token into the settings file under the name the message proposes: from then on every task is tried against it.

## A task

Write what should be different, as you would tell a colleague who knows the project: `/task after a failed payment the user should get a message with a retry button`. Several at once are fine; they are built one after another.

What happens: the map is read; the change is made by one coder in the project's own style; the touched tests run; a risky change is checked by a second agent; then the product is started here and the scenarios the change touches are walked through as a user would: in the browser, in Telegram, by a request, by a look at the data. Then you get the report:

- **What was done**, in words.
- **Tested automatically**: the tests, and every end-to-end scenario by name with what came back.
- **Not tested, and why.**
- **Try by hand**: exact steps, only for what needs your own eyes.
- **Risks**, and the step that brings the change to your users.
- **Waits for your yes**: the commit message and where the commit goes.

Nothing is committed yet. You answer:

- **yes**, in any words: the change is committed under your name and pushed by your rule. With several tasks waiting, say which.
- **remarks**: they are fixed, what changed is checked again, a new short report comes.
- **no**: the task is dropped; its change is kept in a stash of `product/`.

Several tasks given together each get their own report and their own yes. The change of the last one stands in `product/`; the others are put aside and come back when you approve them, or when you ask to see one.

A question in the middle comes only in two cases: your sentence can be read in two ways that give different results, or a step would touch something live that the card does not allow yet (the list is below). Your answer "always" is written into the card, and the question does not come again.

## What the flow asks before doing

Unless the card's section Permissions already allows it:

1. writing to, migrating or restoring a live database;
2. real money: a payment, a refund, a paid call;
3. a message that reaches real people;
4. changing or deleting in bulk in an outside service;
5. starting a second copy of a bot or a worker whose live copy uses the same token or queue.

## What is never done here

- No commit and no push before your yes for that task. No commit under another name, no AI mark anywhere.
- No value of a setting in the chat, in a report or in a file. The settings files are loaded by the programs; opening them as text is denied by `.claude/settings.json`.
- No deploy, no connection to a server, no account created.
- No force push, no changed identity, no rewritten history, no touch on changes the flow did not make.

## While it runs, and after a break

- Permission mode Auto. A force push, a changed identity and reading secrets files are refused by the settings; a commit typed in `product/` is refused by the commit check.
- `kb/tasks.md` shows every task with its status, its reports, its approval with your words, and its commit. `sh .claude/scripts/py.sh .claude/scripts/lane.py status` shows what is open and what waits for you, `... lane.py times` the minutes per task.
- A usage limit or a closed window stops the work. `/task` goes on from the journal: a task that waited for your yes still waits, with its report.
- A task that fails is dropped with its reason; what it had changed is kept in a stash of `product/` (`git -C product stash list`), nothing is deleted.
- You worked on the project elsewhere and pushed: nothing to do, a task brings the branch up to date before it starts. The branch here and the remote went apart: the task stops and names the command; joining them is yours.
- You changed a file in `product/` yourself while a task waited: the commit is refused, because the code is no longer what was reported. Say so, and you get a new report.

## Turning the balance

| You want | Change |
|---|---|
| Another push rule | `- Push:` in `kb/project.md`: `working`, `none` or `separate` (with `- Branch prefix:`) |
| Fewer questions before starts | A line under Permissions in `kb/project.md`, or the answer "always" when the question comes |
| A service treated as test | Its row in the card's table Live and test |
| More checking for a task | Say it in the task: "as high". Or add the place to §Fragile places of `kb/map.md` |
| The full checks to run, or not to | The row `Full checks` in the card's section Commands: a task runs it when it is there |
| Another budget for the full checks | `BUDGET` and `LIMIT` in `.claude/scripts/lane.py` |
| A cheaper independent check | `model: sonnet` in `.claude/agents/checker.md`: faster, finds less |
| The settings files readable as text | Your own edit of `.claude/settings.json`: the lines `Read(**/.env)`, `Read(**/.env.local)`, `Read(**/.env.*.local)`, `Read(**/.env.dev*)`, `Read(**/.env.stag*)`, `Read(**/.env.prod*)` of `deny`. Their values then reach the model's context |
| A deploy for a project that has none | Ask for it as a task; `guide/deploy-template/` is the start, and you run `./deploy.sh` yourself |
