# Stack pack: Python backend

A filled-in set of conventions for code that is a Python backend built with uv, ruff, mypy and pytest. It is content for slots the setup already has, not a new skill or agent: the agents stay stack neutral and read the stack from the notes of each repository (`kb/repos/<repo>.md`) and from the repository's own rule files.

Optional. Nothing here is loaded by any session until you apply it. A project on another stack ignores this folder or deletes it.

## When to use it

In this variant every repository belongs to the team, and the team's rules win. Its rule files (`CLAUDE.md`, `AGENTS.md`) are never edited from this folder.

| Situation | Use |
|---|---|
| A team repository in Python with written rules | Only the lines its rules are silent on and its code already follows |
| A team repository in Python without written rules | The lines the code already follows. Where the pack and the code disagree, the code wins |
| Not Python, or no backend | Nothing. Copy the three-file shape if you write a pack for another stack |

## Files

| File | What | Goes to |
|---|---|---|
| `conventions.md` | Layout, commands, conventions (layering, typing, errors, logging, configuration and secrets, database, API, naming), testing, known traps | `kb/repos/<repo>.md`: §Layout, §Commands, §Conventions, §Known traps |
| `review-and-test.md` | The checks a review and a verification add for a Python backend | The reviewer's checklist and the proof rows of `verification-before-completion` (`guide/adapting.md` §Stack knowledge) |

## How to apply it

1. Read the repository's own rule files and code first. Mark in `conventions.md` the lines they already settle: those are left out.
2. Ask the docs-keeper (or write it in a `/claude-setup` session) to put the remaining lines into `kb/repos/<repo>.md`, each under its section, citing the repository where the code shows the convention. The block between the markers is the material; the sections there have the same names.
3. From `review-and-test.md`, add the checklist items that apply to every Python repository of the project as items of `.claude/agents/reviewer.md`, and the proof lines as rows of `verification-before-completion`, in a `/claude-setup` session. Items for one repository only go into its notes (§Conventions).
4. Go through the table "Left open by the pack" at the end of `conventions.md` and fill each point from the repository. Delete the lines for libraries it does not use.
5. Change every line marked (default) that the team sees differently, then remove the marks.

The section names `Commands`, `Conventions` and `Known traps` of `kb/repos/<repo>.md` are read by the agents: keep them as they are.

## How the agents get it

| Agent | Reads | Through |
|---|---|---|
| coder | Commands, conventions, known traps | `kb/repos/<repo>.md`, read at the start of every run |
| reviewer | Conventions, known traps, and the checklist items | `kb/repos/<repo>.md` and its own `.claude/agents/reviewer.md` |
| tester | Commands, the proof rows | `kb/repos/<repo>.md` and `verification-before-completion` |
| planner | Layout and conventions, to name where a change lands | `kb/repos/<repo>.md` |

Nothing of this folder goes into a team repository. The text of the pack names no task ID, no agent and no AI tooling, so a line of it may still show up in a commit or a review reply: keep it so when you edit it.

## What the pack leaves out on purpose

- No sample code: a model, a schema or a handler is written from the repository's own code, not from a template.
- No tool that sends a query to an outside service to fetch library documentation. Reading public documentation on the web is already allowed by `CLAUDE.md` §Permissions.
- No rule about commits, branches or attribution: `CLAUDE.md` §Git and `kb/repos/<repo>.md` §Conventions hold those.
- No migration tool, no framework choice, no way to start the product: these are facts of one repository (the table at the end of `conventions.md`).
