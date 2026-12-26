# {{PRODUCT_NAME}}

<!-- TEMPLATE for product/CLAUDE.md, the conventions file inside the product repository.
     The developer fills it on day one when setting up product/ (README.md §Start a project; Claude may draft it);
     later the coder keeps it and the README current (commands, conventions, known traps) and reports that in the
     Docs: line of its report.
     Delete every row and line that does not apply. Lines marked (web) fit a web product with a local stack and
     sign-in: keep them for one (without the mark), delete them for a command line tool, a library or an API without sign-in.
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
Local addresses: {{URLS_AND_PORTS}}. (web)

| Command | What it does |
|---|---|
| `{{START}}` | Build and start the local stack (web) |
| `{{STOP}}` | Stop it and keep its data (web) |
| `{{SEED}}` | Local only: add demo data and test users; safe to run twice (web) |
| `{{LINT}}` | Linter and format check |
| `{{TYPECHECK}}` | Type check |
| `{{TEST_FAST}}` | Fast tests while working: at most about 15 seconds, no live server, no large files |
| `{{TEST}}` | All unit and integration tests |
| `{{E2E}}` | Browser tests; what must be running first (web) |
| `{{CHECK_ALL}}` | The full checks: every lint, type check, test and build; must pass before work is called done. Target: at most {{SECONDS}} seconds |

## Conventions

- {{WHERE_LOGIC_LIVES_AND_HOW_MODULES_ARE_SPLIT}}
- {{HOW_SETTINGS_AND_SECRETS_ARE_READ}}
- {{TYPING_FORMATTING_NAMING}}
- {{HOW_SCHEMA_CHANGES_ARE_MADE}}

## Security rules

- No secrets in the repository; local settings stay in a git-ignored file with an example beside it.
- Every endpoint requires authentication unless the code says otherwise explicitly, with the reason. (web)
- Authorization is checked on the server for every route and API call, never only in the UI. (web)
- Never return exception text, stack traces, versions or setting values to clients; log them on the server.
- {{PRODUCT_SPECIFIC_RULES}}

## Testing

- Every change ships with tests.
- Heavy tests (a live server, large files, a browser) carry their own marker and stay out of the fast set.
- When the full checks grow past their target: share one server per group, run tests in parallel (own port and own folder each), shrink the data. Never by dropping a test.
- Access-related changes test both an allowed user and a refused user. (web)
- `{{CHECK_ALL}}` passes before work is called done.

## Known traps

One line each: the symptom, the real cause, how to check. Add a trap when one bites.

## Git

- {{BRANCHING_FOR_EXAMPLE_WORK_ON_MAIN_ONE_COMMIT_PER_ACCEPTED_PIECE_OF_WORK}}
- Commit messages: English, imperative mood, short.
- No co-author trailers and no tool-generated lines in commit messages.
