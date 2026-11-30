# Stack pack: Python backend

A filled-in set of conventions for a product whose code is a Python backend built with uv, ruff, mypy and pytest. It is content for slots the setup already has, not a new skill or agent: the agents stay stack neutral and read the stack from `product/CLAUDE.md`.

Optional. Nothing here is loaded by any session until you apply it. A product on another stack ignores this folder or deletes it.

## When to use it

| Situation | Use |
|---|---|
| A new Python backend, no conventions yet | The whole pack, as the first content of `product/CLAUDE.md` |
| An existing Python codebase with its own conventions | Only the lines the code already follows, plus `review-and-test.md`. Where the pack and the code disagree, the code wins |
| A repository that belongs to a team with written rules | The team's rules win. Use the pack only where they are silent |
| Not Python, or no backend | Nothing. Copy the three-file shape if you write a pack for another stack |

## Files

| File | What | Goes to |
|---|---|---|
| `conventions.md` | Layout, commands, conventions (layering, typing, errors, logging, configuration and secrets, database, API, naming), testing, known traps | `product/CLAUDE.md`: its sections replace the template's sections of the same name |
| `review-and-test.md` | The checks a review and a verification add for a Python backend | `product/CLAUDE.md`, after the conventions: two new sections, `Review checklist` and `What counts as proof` |

## How to apply it

1. The repository setup task creates `product/CLAUDE.md` from `guide/product-CLAUDE.template.md`. Tell it in the task text to use this pack, or paste by hand afterwards.
2. From `conventions.md` paste the block between the markers. Its `Layout`, `Commands`, `Conventions`, `Testing` and `Known traps` take the place of the template's sections with these names. Keep from the template: `Purpose`, `Security rules`, `Git`, the rows for start, stop and seed in `Commands`, and the two access lines of `Testing`.
3. From `review-and-test.md` paste the block between the markers below `Testing`.
4. Go through the table "Left open by the pack" at the end of `conventions.md` and fill each point from the project. Delete the lines for libraries the product does not use.
5. Change every line marked (default) that the project sees differently, then remove the marks.
6. Record the choices that someone may reopen (framework, ORM, migration tool) as decisions through the task that made them, not in this folder.

The section names `Commands` and `Known traps` are read by the agents and the skills: keep them as they are.

## How the agents get it

| Agent | Reads | Through |
|---|---|---|
| coder | Layout, commands, conventions, testing, known traps | `product/CLAUDE.md`, read at the start of every run |
| reviewer | The same, and `Review checklist` | `product/CLAUDE.md`. Its own checklist in `.claude/agents/reviewer.md` stays as it is |
| tester | `Commands`, `Testing`, `What counts as proof` | `product/CLAUDE.md` |
| planner | `Layout` and `Conventions`, to name where a change lands | `product/CLAUDE.md` |

`product/CLAUDE.md` is delivered to the customer with the code. The pasted text is written for that: no task ID, no agent, no AI tooling. Keep it so when you edit it.

For a backend without a user interface also see `guide/adapting.md` §The stack, rows "Not a web application with sign-in" and "No user interface": the `ui-kit` skill and the frontend item of the reviewer go.

## What the pack leaves out on purpose

- No sample code: a model, a schema or a handler is written from the product's own code, not from a template.
- No tool that sends a query to an outside service to fetch library documentation. Reading public documentation on the web is already allowed by `CLAUDE.md` §Permissions.
- No rule about commits, branches or attribution: `CLAUDE.md` §Git and the template's `Git` section hold those.
- No migration tool, no framework choice, no way to start the product: these are facts of one project (the table at the end of `conventions.md`).
