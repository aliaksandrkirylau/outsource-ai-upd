# Project: <name>

<!-- TEMPLATE The project card. The scout copies it to kb/project.md at /connect and fills it from what is really in
     the project. lane.py reads the lines Branch, Push, Branch prefix and Confirmed and the row `Full checks`: keep these
     words. A fact names its file; what is not known is written as `unknown`. Names of settings, never their values.
     At most 60 lines. Delete this comment in kb/project.md. -->

- Connected: <YYYY-MM-DD>
- Confirmed: 
- Repository: <the link, or the path of a local project without a remote>
- Branch: <the working branch, as the project names it>
- Push: <working | none | separate>
- Branch prefix: <only for Push separate: what stands before the task name, for example feature/>
- Commit style: <language, form, prefix, with two real messages>
- Identity: <the name and email the commits will carry>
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

- Throwaway settings: <local/test.env and the database it names, or: the tests need none>
- Not run, and why: <the start of the product, a worker, a migration: they need real services>

## Red at connecting

<!-- What failed before any task: the test, the lint finding, the command. It is not a task's fault and not its job. -->

## Open points

<!-- What could not be found out, and what the user should decide. A line leaves when it is settled. -->
