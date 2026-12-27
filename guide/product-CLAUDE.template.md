# <product>

<!-- Template of product/CLAUDE.md, filled by the coder in the first task. Delete this comment and what does not apply.
     It goes into the repository: no internal IDs, no mention of agents or AI tools.
     The words `Install` and `Full checks` stay as they are: a script reads these two rows. One command per row, parts joined with &&. -->

<What it does, in two sentences. Stack.>

## Commands

| Command | What it does |
|---|---|
| `<start>` | Starts the product on this machine |
| `<install>` | Install: the packages of the lock file, in seconds when nothing changed (`uv sync --frozen`, `npm install --prefer-offline --no-audit --no-fund`) |
| `<test file>` | One test file, while working |
| `<module>` | The tests of one module: what a task runs at its end |
| `<full>` | Full checks: lint, types, all tests in parallel, build. Aim: 30 seconds, at most 60 |

## Layout

One row per module: what it owns and where its tests are.

| Path | What |
|---|---|

## Conventions

- <where logic lives, how settings are read, how the schema changes>

## Known traps

One line each: the symptom, the cause, how to check.
