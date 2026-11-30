# {{PRODUCT_NAME}}

<!-- TEMPLATE for product/CLAUDE.md, the conventions file inside the product repository.
     The repository setup task creates it; later the coder keeps it and the README current (commands, conventions,
     known traps) and reports that in the Docs: line of its report.
     The agents rely on the section names "Commands" and "Known traps": keep them.
     §Git must say the same as the working folder's CLAUDE.md §Git.
     A Python backend: fill the sections from guide/stack-packs/python-backend/ (its README says how).
     This file is delivered to the customer with the code: no task IDs, no mention of agents or AI tooling,
     nothing from the knowledge base. Delete this comment. -->

## Purpose

{{ONE_PARAGRAPH_WHAT_THE_PRODUCT_DOES}}
Stack: {{LANGUAGES_FRAMEWORKS_DATABASE_HOW_IT_RUNS_LOCALLY}}.

## Layout

| Path | What |
|---|---|
| `{{PATH}}` | {{WHAT_LIVES_THERE}} |

## Commands

First run: {{STEPS}}.
Local addresses: {{URLS_AND_PORTS}}.

| Command | What it does |
|---|---|
| `{{START}}` | Build and start the local stack |
| `{{STOP}}` | Stop it and keep its data |
| `{{SEED}}` | Local only: add demo data and test users; safe to run twice |
| `{{LINT}}` | Linter and format check |
| `{{TYPECHECK}}` | Type check |
| `{{TEST}}` | Unit and integration tests |
| `{{E2E}}` | Browser tests; what must be running first |
| `{{CHECK_ALL}}` | Every lint, type check, test and build; must pass before work is called done |

## Conventions

- {{WHERE_LOGIC_LIVES_AND_HOW_MODULES_ARE_SPLIT}}
- {{HOW_SETTINGS_AND_SECRETS_ARE_READ}}
- {{TYPING_FORMATTING_NAMING}}
- {{HOW_SCHEMA_CHANGES_ARE_MADE}}

## Security rules

- No secrets in the repository; local settings stay in a git-ignored file with an example beside it.
- Every endpoint requires authentication unless the code says otherwise explicitly, with the reason.
- Authorization is checked on the server for every route and API call, never only in the UI.
- Never return exception text, stack traces, versions or setting values to clients; log them on the server.
- {{PRODUCT_SPECIFIC_RULES}}

## Testing

- Every change ships with tests.
- Access-related changes test both an allowed user and a refused user.
- `{{CHECK_ALL}}` passes before work is called done.

## Known traps

One line each: the symptom, the real cause, how to check. Add a trap when one bites.

## Git

- {{BRANCHING_FOR_EXAMPLE_WORK_ON_MAIN_ONE_COMMIT_PER_ACCEPTED_PIECE_OF_WORK}}
- Commit messages: English, imperative mood, short.
- No co-author trailers and no tool-generated lines in commit messages.
