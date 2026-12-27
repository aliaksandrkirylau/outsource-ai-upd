---
name: connect
description: >-
  Connects an existing project to this folder, once: brings a working copy into product/, has the
  scout study it and write the project card and the map, settles with the user the working rules,
  what is live and what is for tests and what may be done without asking, and starts the product
  here for the first time. Started only by typing /connect.
argument-hint: "<link or path of the project> | again"
disable-model-invocation: true
---

# /connect: get to know the project

You are the orchestrator, in the main session. You bring the working copy, brief the scout and talk to the user; the reading is the scout's. Until step 4 you ask nothing.

Argument: `$ARGUMENTS`

| Argument | Do |
|---|---|
| A link or a path, no `kb/project.md` yet | Steps 1 to 6 |
| Nothing, `product/` already holds a repository the user put there, no card | Steps 1 and 3 to 6: the working copy is used as it stands, with its settings files |
| Nothing or the same project, the card has no date behind `Confirmed:` | From the first step that is missing: `product/` (2), the card and the map (3), the talk (4) |
| Nothing, the card is confirmed | `sh .claude/scripts/py.sh .claude/scripts/lane.py status`, in a few lines; daily work is `/task` |
| `again` | The project changed a lot outside this folder: step 3 with the brief "connect again: bring the card and the map up to date", then the user sees only what differs |
| Another project while one is connected | Refuse: one folder holds one project. A second project gets its own copy of this folder |

## 1. The ground

One message: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; `git --version`; `git config user.name` and `git config user.email` are set. A problem here is told to the user at once: without it nothing can be committed.

## 2. The working copy

The project comes as a clone into `product/`, which the git of this folder ignores. The user's other folder of the project is only read: it holds their uncommitted changes, and two copies of one branch that both change would go apart.

- A link: `sh .claude/scripts/py.sh .claude/scripts/checks.py limit 300 -- "git clone <link> product"`.
- A path to a local project that has a remote: clone from that remote, on the branch the user's folder stands on, without printing the link (it may carry a password): `git clone -b "$(git -C <path> branch --show-current)" "$(git -C <path> config --get remote.origin.url)" product`. Then, read only: `git -C <path> status --porcelain | wc -l` (changes that are not committed), `git -C <path> rev-list --count @{u}..HEAD` (commits that are not pushed), and `git -C <path> status --porcelain --ignored | grep '^!!'` (the names of what git ignores there: settings files, a local database, uploads). Names only; no file is opened. All three go into the talk of step 4.
- A path to a local project without a remote: `git clone --no-hardlinks <path> product`. The push rule is then `none`: the flow commits in the working copy, and the user takes the commits with `git pull <this folder>/product <branch>` in their own folder.
- Reading proves no right to push. With a remote: `git -C product push --dry-run origin HEAD` sends nothing and says whether a push would be let in. No: an open point for step 4, and the rule `none` until the user has given access.
- A clone that fails (no access, a wrong link): tell the user what git said, and stop.
- The name and email the commits will carry: `git -C product config user.name` and `git -C product config user.email`. They go into the talk as they are. The flow never sets or changes them.

## 3. The scout

Launch `scout`: `connect`. It collects the facts with a script, reads what matters, runs the project's own checks, finds out how the product is started here and which services may be live, writes `kb/project.md` and `kb/map.md` and proposes the working rules. It returns at most 35 lines; keep them, not the files it read.

## 4. The talk

One message to the user, in their language, short enough to be read in three minutes. Then the questions, through AskUserQuestion where the answer is a choice, at most four at a time.

What was found:
- what the project is, in three to five lines: what it does, the stack, the size, how it runs;
- how a new version reaches the users; the checks (what was run, how long, the result, what was red before anything was touched); the three to five most fragile places;
- what the working copy does not hold: changes that are not committed and commits that are not pushed in the user's own folder (step 2).

What the user settles, once:
- **The working rules.** The branch the work goes to. Commit and push, always after the user's approval of the task: the proposed rule and its reason. `working`: one commit per approved task, pushed to the working branch. A push that starts a deploy by itself: `separate` (a branch per task, pushed; the user merges) or `none` (commits stay in the working copy; the user pushes). The flow never deploys. The style of the commit messages. The name and email the commits will carry, shown as git has them: wrong ones the user corrects with their own `git config`.
- **The settings files.** Which the product loads (names from the scout) and which of them stand in `product/`. Missing ones: copied from the user's folder (the names of step 2) after the user's yes, or put there by the user. Without them the product is not started here and the report of every task says so.
- **Live and test.** For every service of the card's table: do the settings here point to the real thing or to a test one? Asked plainly, one line each: the database, the bot token, the payment keys, the mail, every outside service. Where it is the real thing, propose the test way and what the user has to do for it once (a test bot from BotFather and its token in the settings file under a name the scout proposes; a local database; the provider's test keys).
- **For the end-to-end checks.** Is there a test bot, a test account of the product, a test database; is the user signed in to Telegram Web in the browser of this session, and as whom. Signing in is the user's own step: no password and no code is ever typed by the flow.
- **Without asking.** Read the list Ask first of `CLAUDE.md` to the user in their words, and ask which of it they allow for good here (for example: "start the bot with the test token: always", "write to the local database: always", "migrations on the server database: ask every time"). What they do not allow is asked each time it comes up.
- that from now on a task is one line, `/task <what to change>`, and ends with a report and a wait for their yes: nothing is committed or pushed before it.

## 5. The answers

- Write the answers into the card: the rules as settled, the table Live and test with the user's words, the test bot, account and database, Telegram Web, and under Permissions one line per permission with the date and the user's words. A rule the user changed is written as they said it. A service nobody could tell about stays `unknown` and counts as live.
- The settings files, after the user's yes: a plain copy, one file at a time, `cp -p "<path>/<name>" "product/<name>"`. Nothing is opened, printed or compared. A copy the permission rules refuse: give the user the command (PowerShell: `Copy-Item "<path>\<name>" "product\<name>"`) and go on when they say it is done. The same for local data the user wants here (a database file, uploads).
- A settings file or local data in `product/` that the project's own `.gitignore` does not cover: one line in `product/.git/info/exclude`. That file is local to the working copy and never part of the project's history; without the line the next task could not start.

## 6. The first start

With the settings in place and the answers on the card, start the product once the way the card says, as far as the answers allow without asking: through `checks.py limit` or in the background with the log in `local/run.log`. Look at it the way the card says (the browser at its address, the test bot in Telegram Web, one request), then stop what you started. Correct the section Running it here with the real commands, seconds and what was seen; what could not be started and why goes there too.

Then `- Confirmed: YYYY-MM-DD` in the card, and five lines to the user: what came up and was seen, what was not started and what it needs, and the first `/task` they can give. Without the date `lane.py start` refuses every task.
