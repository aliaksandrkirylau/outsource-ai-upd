# Project: <name>

<!-- TEMPLATE The project card. The scout copies it to kb/project.md at /connect and fills it from what is really in
     the project; the sections Live and test and Permissions are settled with the user at the end of /connect.
     lane.py reads the lines Branch, Push, Branch prefix and Confirmed and the row `Full checks`: keep these words.
     A fact names its file; what is not known is written as `unknown`. Names of settings, never their values.
     At most 90 lines. Delete this comment in kb/project.md. -->

- Connected: <YYYY-MM-DD>
- Confirmed: 
- Repository: <the link, or the path of a local project without a remote>
- Branch: <the working branch, as the project names it>
- Push: <working | none | separate>
- Branch prefix: <only for Push separate: what stands before the task name, for example feature/>
- Commit style: <language, form, prefix, with two real messages>
- Identity: <the name and email the commits will carry, as git has them for product/. The flow never changes them>
- Deploy: <how a new version reaches the users: by hand with which command, by a push, unknown. The flow never does it>

## Project

- What: <two or three sentences: what it does and for whom>
- Stack: <languages, framework, storage, with the manifest>
- Runs: <the processes or containers, and what starts each>
- Size: <files, lines, the largest parts>
- Outside services: <name, what for, the name of its setting>, or none
- Rules of its own: <what the project's CLAUDE.md, README or CONTRIBUTING ask for>, or none

## Commands

Only what was really run at connecting, with its result. `Full checks` is a row only when the command was green and
took under 120 seconds; otherwise the reason stands below the table and a task runs the related tests alone.

| Command | What it does | Seconds | Result at connecting |
|---|---|---|---|
| `<install>` | Install: the packages, as the project installs them | | |
| `<one test file>` | One test: the form of the command for a single file | | |
| `<lint>` | Lint: as the project has it set up | | |
| `<full>` | Full checks: all tests, and the lint when there is one | | green |
| `<end to end>` | End to end: the project's own browser or API tests, the form for one scenario | | |

## Running it here

- Settings files: <the files in product/ the programs load, for example `.env`; where their names are listed (`.env.example`); missing: which, and what cannot run without it>
- Start: `<command>` <what comes up and where: the site on http://localhost:8000, the worker, the bot>
- Ready when: <the line in the log or the address that answers>
- Stop: `<command>` <only what Start brought up>
- Data: <what the product needs to start: the database container, a migration of the local database, a seed>
- Look at it: <the browser at an address with which account; Telegram Web with which bot; a request; a query>
- Not started, and why: <a part that needs something that is not here>

## Live and test

What the settings in `product/` point to. Settled with the user at connecting; a service that is not here counts as live.

| Service | What the settings here point to | Live or test | Without asking | Ask first |
|---|---|---|---|---|
| <Database> | <the local container / the server of the product> | <test / live> | <everything / reading> | <writing, a migration> |
| <Telegram bot> | <the test bot @name / the bot the users talk to> | | <messages to it from the test account> | <starting it while the live copy runs> |
| <Payments> | <test keys / live keys> | | <test payments> | <anything with real money> |

- Test bot: <@name; the name of the setting that holds its token> or none
- Test account: <the login for the product, the name of the setting or the place where its password stands> or none
- Test database: <what it is and how it is made new> or none
- Telegram Web: <signed in as @name in which browser of this machine> or not signed in
- Real people reachable from here: <who would get a message when the product runs with these settings: nobody / the subscribers of the live bot / the customers' emails>

## Permissions

<!-- What the user allowed for good, one line each: the date, what exactly, the user's words. The steps of the list
     Ask first in CLAUDE.md need a line here, or a question. A line leaves when the user takes it back. -->

## Red at connecting

<!-- What failed before any task: the test, the lint finding, the command. It is not a task's fault and not its job. -->

## Open points

<!-- What could not be found out, and what the user should decide. A line leaves when it is settled. -->
