# How to use the variant for a project that already exists

## Commands

| Command | What happens |
|---|---|
| `/connect <path>` | Once: makes `product/` a link to your folder of the project (no copy; `/connect <link>` or `/connect <path> copy` makes a clone instead), studies it, writes the card and the map, settles the rules with you, starts the product here once |
| `/connect again` | The project changed a lot outside this folder: the card and the map are brought up to date |
| `/task <what to change>` | A sentence or a few: the change is made, tried end to end and reported. It is committed after your yes |
| `/task` | Goes on after an interruption; shows what waits for your yes |
| `/task walk` | Every main flow of the product is walked once, by hand and by requests, and the full checks run. What is broken becomes a proposed task. Ten to twenty minutes; proposed after ten finished tasks, sensible before a release |
| `/claude-setup <what>` | Changes the setup itself, in a separate session |

## Connecting

**The shortest way: the install prompt.** Open Claude Code in the folder of your project and paste the prompt of `guide/install-prompt.md`. In nine steps it clones this setup into `.workflow/` inside the project, deletes the setup's own `.git`, hides the folder from the project's git with one line in `.git/info/exclude` (a local file that is never committed), ties it to the project, runs the setup check, and opens the session whose folder is `.workflow/` and which runs `/connect`. In the desktop app that session is opened for you; in a terminal the prompt ends with three lines for you: open the folder, choose the model and the mode Auto, type `/connect`. Daily work then happens in that session: `/task <what to change>`. What to know about this place:

- Your project's git never sees the setup. Other tools may: an image built from the folder with `COPY . .` carries `.workflow/` unless `.dockerignore` names it, and a linter that skips neither dot folders nor git's exclude file walks through it. The prompt reports what it found and edits nothing of yours.
- To take it out: `sh .claude/scripts/py.sh .claude/scripts/lane.py unlink` in `.workflow/`, then delete the folder.
- Everything said below about sharing one folder holds here as well.

The other ways keep the setup in a folder of its own, beside the project.

**The path of the project's folder on this machine** is the usual way: `product/` becomes a link to that folder, and the flow works in the folder itself. Nothing is copied or moved, your settings files and installed packages are used as they stand, and no file of this setup is in your project: the setup stays in its own folder, and your project's git never sees it.

What sharing one folder means:

- A task starts only when the folder has no uncommitted changes and stands on the working branch of the card. Otherwise the flow stops and says so: it never touches your changes and never leaves your branch.
- The change of a task stands in your folder until your yes. One that waits is put aside in a stash named `lane waiting <name>` when the next task starts; leave those stashes to the flow.
- If you edit the code while a task waits, its report no longer fits and the flow reports again before it commits.
- A bot that runs from this folder with the live token: the flow starts no second copy without asking.
- The session is opened in the setup's folder, and your project lies outside it. If the app asks for access to the project's folder, allow it, or add the folder to the session once.
- To take the link away: `sh .claude/scripts/py.sh .claude/scripts/lane.py unlink`. Do this before you delete the setup's folder: some tools follow a link when they delete.

**A link of a repository, or the path followed by `copy`,** gives a clone in `product/`; your other folder is then only read. A local project with a remote is cloned from that remote; what you have not pushed is not in the clone, and the message says how much that is. A local project without a remote is cloned from the folder, and you take the commits back with `git pull <this folder>/product <branch>`. You can also put your working folder at `product/` yourself and type `/connect` without an argument: it is then used as it stands.

Then, in ten to fifteen minutes for about 5000 lines:

1. A script collects the cheap facts in seconds: size, languages, manifests, entry points, commands, tests, CI, deploy files, migrations, branches, last commits, the names of the settings. `sh .claude/scripts/py.sh .claude/scripts/facts.py` shows them at any time.
2. The scout reads what matters and writes `kb/project.md` (the card) and `kb/map.md` (the map). It installs the packages, runs the project's own checks and finds out how the product is started here.
3. You get one message and settle, once:
   - the branch, the push rule (does a push start a deploy by itself?), the commit style, and the name and email the commits will carry;
   - the settings files: in your own folder they are already there; into a clone `.env` and the like are copied after your yes, or you put them there;
   - for every service, whether the settings point to the real thing or to a test one: the database, the bot token, payments, mail;
   - what there is for the checks: a test bot, a test account, a test database, and whether you are signed in to Telegram Web in the browser of the session;
   - what the flow may do without asking, and what it asks every time.
4. The product is started here once, looked at, and stopped. Both files are plain text: correct them whenever you see something wrong.

A bot whose only token is the live one cannot be tried in Telegram without stopping the live copy. Make a second bot at BotFather and put its token into the settings file under the name the message proposes: from then on every task is tried against it.

## A task

Write what should be different, as you would tell a colleague who knows the project: `/task after a failed payment the user should get a message with a retry button`. Several at once are fine; they are built one after another.

What happens: the map is read; the change is made by one coder in the project's own style, the way a good engineer of the stack would build it and not as the quickest patch, and the code it goes through is tidied where that makes the change right (the report says what was refactored); the touched tests run, and the coder shows by requests to the running product what a request can show (the answer of the API, the row in the data); a change that cannot be taken back or cannot be seen by trying (money, access, a migration, messages to real people, files and links that strangers supply) is checked by a second agent. When the change goes through code that another flow shares, that flow is tried once as well. Then, always for a site or a bot, the feature is walked through by hand once, as its user meets it: the pages and forms in the browser, the commands, buttons and keyboards in Telegram. Five minutes, the main path. What counts there is that the function works; a small flaw of look or wording is named in the report and does not hold the task up. Then you get the report:

- **What was done**, in words.
- **Tested**: the tests and requests, and every scenario walked by hand, by name, with what came back.
- **Not tested, and why.**
- **Try by hand**: exact steps, only for what needs your own eyes.
- **Risks**, and the step that brings the change to your users.
- **Waits for your yes**: the commit message and where the commit goes.

For a bug the report also says how it looked before the fix and what the same steps give now, or plainly that it could not be seen here and only the cause in the code was removed. A bug that was neither seen nor found in the code is not "fixed" on a guess: you are asked for the exact steps.

A tiny change (a text, a constant, a small condition) is reported in three lines: what is different, how it was proven, the commit that waits.

Nothing is committed yet. You answer:

- **yes**, in any words: the change is committed under your name and pushed by your rule. With several tasks waiting, say which.
- **remarks**: they are fixed, what changed is checked again, a new short report comes.
- **no**: the task is dropped; its change is kept in a stash of `product/`.

Several tasks given together each get their own report and their own yes. The change of the last one stands in `product/`; the others are put aside and come back when you approve them, or when you ask to see one.

**A large task** (more than about three modules, or half an hour of work) starts with one short message instead of code: what will be different, what is not included, the two to four parts it is cut into and in which order. Your yes starts the work; remarks change the plan. Then each part is built, reported and committed on its own. If you want no such message, write so in the task.

Otherwise a question in the middle comes only in two cases: your sentence can be read in two ways that give different results, or a step would touch something live that the card does not allow yet (the list is below). Your answer "always" is written into the card, and the question does not come again.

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
| More checking for a task | Say it in the task: "as high". Without it the second agent comes only for money, access or secrets, a migration or deleting in bulk, messages to real people, and what strangers supply |
| A larger refactoring | Order it as a task: `/task split handlers.py by feature, nothing may behave differently`. What the coders saw on the way stands in `kb/tasks.md`, §Findings |
| The reminder of a full walk earlier or later | `WALK_EVERY` in `.claude/scripts/lane.py` |
| A longer or stricter walk by hand | The five minutes and the one round of fixing in `.claude/skills/task/SKILL.md`, §The end-to-end pass |
| The full checks to run, or not to | The row `Full checks` in the card's section Commands: a task runs it when it is there |
| Another budget for the full checks | `BUDGET` and `LIMIT` in `.claude/scripts/lane.py` |
| A cheaper independent check | `model: sonnet` in `.claude/agents/checker.md`: faster, finds less |
| When an agent compacts its context | `autoCompactWindow:` in `.claude/agents/*.md`, in tokens, at least 100000 (Claude Code 2.1.296 or later). It is a threshold, not a hard limit; too low, and the agent compacts again and again and loses details |
| The settings files readable as text | Your own edit of `.claude/settings.json`: the lines `Read(**/.env)`, `Read(**/.env.local)`, `Read(**/.env.*.local)`, `Read(**/.env.dev*)`, `Read(**/.env.stag*)`, `Read(**/.env.prod*)` of `deny`. Their values then reach the model's context |
| A deploy for a project that has none | Ask for it as a task; `guide/deploy-template/` is the start, and you run `./deploy.sh` yourself |
