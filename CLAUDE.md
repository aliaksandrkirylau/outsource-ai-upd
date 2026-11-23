# {{PROJECT_NAME}}: working folder

<!-- TEMPLATE. Replace every {{...}} in this file, in kb/ and in .claude/skills/ui-kit/, then delete this comment.
     Find them: grep -rn "{{" CLAUDE.md kb .claude
     How to start a project and how to adapt the setup: README.md and guide/adapting.md. -->

Outsourced project for {{CUSTOMER}}: {{ONE_SENTENCE_ABOUT_THE_PRODUCT}}. One developer, {{DEVELOPER_NAME}}; all code is written through Claude Code. Details: `kb/overview.md`.

## Project

Skills and agents read these values from here; change them in this table only.

| Field | Value |
|---|---|
| Customer | {{CUSTOMER}} |
| Developer | {{DEVELOPER_NAME}} |
| Engagement | Time and materials, one full-time developer; working day: {{HOURS_PER_DAY}} h |
| Daily | {{DAILY_TIME_AND_ZONE}} |
| Demo | {{DEMO_DAY_AND_RHYTHM}} |
| Customer channel | {{CHAT_OR_EMAIL}}: the developer posts, Claude only drafts |
| Product repository | `product/`: remote `{{REPO_REMOTE}}`, branch `{{BRANCH}}` |
| Git identity (repo-local in `product/`) | {{GIT_NAME}}, {{GIT_EMAIL}} |

## Start here

- `kb/README.md`: router to the knowledge base (where every fact lives, IDs, who writes what).
- `kb/delivery-plan.md`: current week, tasks and their status.
- Rules that load automatically: `.claude/rules/writing-style.md` (always), `.claude/rules/kb-conventions.md` (when working in `kb/`).

## Layout

| Path | What | Rule |
|---|---|---|
| `docs/` | Customer documents, raw meeting transcripts (`docs/meetings/`) and our presale files, as received | Read-only for content. Adding, moving, renaming or deleting: see Permissions |
| `kb/` | Knowledge base, written for agents | Never goes into the product repository |
| `.claude/` | Agents, skills, rules, settings | |
| `outbox/` | Files prepared for the customer (the developer sends them) | Never in the product repository; no internal IDs or AI mentions inside |
| `local/` | Local-only helper files for the developer's machine (compose overrides, seed data with real addresses, screenshots) | Never in the product repository |
| `guide/` | The manual of this setup for the developer: cheat sheet, how to adapt it, lessons | `guide/cheat-sheet.md` is kept current by `/claude-setup` |
| `product/` | The git repository with the product code (see Project) | Its own `CLAUDE.md` (created by the repository setup task from `guide/product-CLAUDE.template.md`) holds code conventions and commands |

## Workflow

| Command | When |
|---|---|
| `/task [T-NNN \| text]` | Take the next task: checkpoint 1 (approve the card), automated build, checkpoint 2 (accept the result). Orchestrator rules are in the skill |
| `/daily-prep` | Before the daily |
| `/process-meeting` | After a meeting, when customer answers arrive, when a new document lands in `docs/` |
| `/worklog` | End of the day |
| `/demo-prep` | Before the demo |
| `/checkup [quick]` | For the developer only: kb consistency, archive of closed items, tidying `docs/` (full run only, after approval), setup check (report only), grill on conflicts, project status. `quick` gives the status only |
| `/claude-setup [problem \| change]` | Fix or change this Claude Code setup itself. The session then works only on the setup, never on the project. History in `.claude/CHANGELOG.md` |

Agents (`.claude/agents/`): `planner` (task card), `coder` (implementation), `reviewer` (review, read-only on code), `tester` (verification by running the system), `docs-keeper` (knowledge base). `/task` launches all of them; the other skills may launch `docs-keeper`. Type `/task` to start a task: it never starts on its own.

## Always

- Talk to the developer in {{DEVELOPER_LANGUAGE}}. Write every file in English.
- Never invent a requirement or a fact. Unknown becomes a question in `kb/open-questions.md`.
- To the developer: words first, the ID in brackets after; short by default, more only when asked (`.claude/rules/writing-style.md`).
- Dates and estimates in days only organise the work. Never propose to cut scope, split a task or drop work because of them, and never call the project behind because of a day count.
- Evidence before claims: nothing is "done" or "works" without a check run in this session (`verification-before-completion`).
- Claude drafts messages for the customer; the developer sends them. Never post to a chat, a tracker or email.

## Git

- Allowed without asking: commands that change nothing, such as `git status`, `git log`, `git diff`, `git show`, `git fetch`, `git blame`, `git branch` (listing), `git remote -v`, `git rev-parse`.
- Only when the developer asks or approves: every command that changes the repository, the index, the working tree or a remote, such as `add`, `commit`, `push`, `pull`, `merge`, `rebase`, `reset`, `revert`, `checkout` or `switch` that changes files, `restore`, `stash`, `tag`, `branch -d`, `cherry-pick`, `clean`, `remote add`.
- `/task`: the developer's accept at checkpoint 2 approves the commit and the push of that task's files to the branch named in Project. The permission prompt for that command stays.
- Commits, pull requests and everything pushed go out only under the developer's own name and git identity. Never add `Co-Authored-By: Claude` or any other co-author trailer, never add "Generated with Claude Code", and never put any other AI marker in commit messages, pull requests, branch names or code comments. Never change `git config` identity settings.
- Commit messages: English, imperative, short; no task IDs unless the developer asks.

## Permissions

- Allowed: read any file in this folder; edit `kb/` (by role, see `kb/README.md`) and `product/`; edit `.claude/`, `guide/cheat-sheet.md` and this file only in a `/claude-setup` session; run local tests, linters, type checks, builds and the local stack; read public documentation on the web.
- Ask first: deleting files or folders, `rm -rf` of anything, installing global tools, writing outside this folder, running database commands that drop or truncate data, anything that touches an external system (the customer's cloud and its command line tools, deployments, DNS, customer accounts, sending email).
- `docs/`: every write needs the developer's confirmation (the permission prompt in `.claude/settings.json`). `/process-meeting` may add a new file as received. Moving, renaming or deleting is proposed only by a full `/checkup` (never `quick`) or asked for by the developer directly, and applied after approval. The content of a customer file is never edited.
- Never: edit the content of a file in `docs/`; put secrets or customer documents into the product repository; push or deploy on your own initiative.
