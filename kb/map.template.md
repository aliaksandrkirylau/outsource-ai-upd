# Map: <name>

<!-- TEMPLATE The map an agent reads instead of the code. The scout copies it to kb/map.md at /connect; /task keeps
     it true after every change that made a line wrong. Every line names a file (`path` or `path:line`); what is not
     known is written as `unknown`. For a project of 5000 lines: 60 to 150 lines. Delete this comment in kb/map.md. -->

## Modules

| Path | What it owns | Rests on |
|---|---|---|

## Data

- <the storage; the models or tables that matter, with their file; who writes them>
- Schema changes: <how one is made here, and the last one>

## Main flows

1. <what starts it> -> `<file>` <function> -> ... -> <what the user sees and what is stored>

## Outside services

| Service | Called in | Without it | Can it be tried safely |
|---|---|---|---|

## Where to change what

| To change | Look at |
|---|---|
| A text the user sees | |
| A new command, handler or page | <where it is registered> |
| A setting | <where it is read, where it is listed> |
| The schema | |

## Conventions

As they are in the code, not as they should be: the language of comments and texts, names, where the logic lives, how
errors are handled and logged, the formatter, how the tests are written.

## Fragile places

One line each: the place, what goes wrong there, the sign of risk (money, access, secrets, a migration, deleting in
bulk, messages to real people, two processes on the same data). A task that touches one gets the look at the diff
at exactly that place; it is `high` only when the sign is money, access or secrets, a migration or deleting in bulk,
messages to real people, or what strangers supply.
