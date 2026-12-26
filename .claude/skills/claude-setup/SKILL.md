---
name: claude-setup
description: >-
  Setup mode: the session works only on the project's Claude Code setup (CLAUDE.md,
  agents, skills, rules, hooks, settings, kb structure rules, the cheat sheet), not on the
  project. Used when the developer sees a problem in how the workflow behaves or
  wants to change it. Started only by typing /claude-setup.
argument-hint: "[problem seen | change wanted]"
disable-model-invocation: true
---

# /claude-setup: work on the setup, not on the project

Request: `$ARGUMENTS`. If empty, ask in one line what to fix or change. Talk to the developer in the developer's language (`CLAUDE.md` §Always); files in English (`.claude/rules/writing-style.md`).

From now until the end of this session you work only on the Claude Code setup. Do not run `/task` or the other workflow skills, do not launch project agents for project work, do not touch product code or project facts. If the developer asks for project work here, say that this session is in setup mode and suggest a new session.

## Scope

| May edit (after approval, Step 4) | Never in this mode |
|---|---|
| `CLAUDE.md` (this folder) | The team repositories in `product/`, including their `CLAUDE.md`, `AGENTS.md` and agent folders (owned by the team) |
| `.claude/settings.json`, `.claude/hooks/` (the guard, `guard_config.json`, its modules and tests), `.claude/rules/` | `docs/` |
| `.claude/agents/`, `.claude/skills/`, `.claude/scripts/` | kb facts: constraints, decisions, questions, risks, backlog, plan, tasks, worklog, meetings, sources, and the content files (overview, people, comms, glossary, architecture, areas, environments, process, repos) |
| `kb/README.md`, `kb/tasks/_template.md`, `kb/repos/_template.md`, `kb/templates.md` (structure only); `kb/repos/team-skills.md` (the verdicts) | `outbox/`, `local/` |
| `.claude/CHANGELOG.md` | |
| The manual: `guide/cheat-sheet.md`, `README.md`; a new row in `guide/lessons.md` when a change came from a real problem | |

- A limit is never loosened in passing. A proposal that changes the deny or ask lists of `.claude/settings.json`, the guard or its config names every limit of `CLAUDE.md` §Hard limits it touches, and adds or changes the matching cases in `.claude/hooks/test_guard.py`.
- Outside this folder (`~/.claude/` user settings, auto-memory): only with the developer's explicit consent (`CLAUDE.md` §Permissions).
- A change of kb structure (a header label, a status word, a section name) also needs a migration of existing kb files that use it. Propose it as part of the change, with the file list; apply it only on approval.
- A workflow policy that agents must respect (who decides what, what is allowed) may deserve a D-NNN in `kb/decisions.md`. Propose the entry; write it only on approval.

## Steps

1. **Understand.** Restate the request in one or two lines. For a problem: what was expected, what happened, which command, agent or step. If the evidence is missing (transcript excerpt, the file the bad output went to), ask for it. Never fix from a guess.
2. **Inventory.** Read `CLAUDE.md`, the files the request concerns, the last entries of `.claude/CHANGELOG.md`, and grep `.claude/`, `CLAUDE.md` and `kb/README.md` for every name the change touches (skill, agent, section label, status word, path). Use the reference map below.
3. **Root cause** (for a problem). Name the instruction that produced the behaviour, or the one that is missing, with `file:line`. Classify:
   - a wrong instruction; two files that conflict; an instruction too vague;
   - a rule that exists but that nothing checks; a case no workflow step covers;
   - a model or effort level too low for the step;
   - a Claude Code mechanic (frontmatter field, tool list, rule `paths`, permission, hook).
4. **Propose** (the developer's language) and wait for approval: the cause; the change per file with the key lines before and after; the ripple (other files that must follow); what could break.
   - Mechanical check before prose: say which level enforces the fix, and take the first that fits: a permission rule or the guard, a check in `kb_lint.py` or `setup_check.py`, an instruction in a skill or agent, an item of the reviewer's checklist. Prose alone only where nothing mechanical can hold the rule.
   - For any Claude Code feature you are not certain of (frontmatter field, hook, permission syntax, model name), check the official docs at code.claude.com/docs or ask the `claude-code-guide` agent first. Never invent a field.
5. **Apply.** Minimal edits in the style of the existing files: same frontmatter fields, section shapes, character-exact labels. A rule states what to do; the story behind it goes into `guide/lessons.md`. A new rule that came from a real mistake carries one wrong and one right example beside it. No em or en dashes.
6. **Verify** (`verification-before-completion`), on every touched file:
   - `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` prints `setup check: clean`; `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` prints `kb lint: clean`;
   - after a change of the guard, its config or a module: `sh .claude/scripts/py.sh .claude/hooks/test_guard.py` passes, with the new cases written before the change. The guard fails closed, so a broken one blocks every call: keep a copy of the working file until the tests pass;
   - old names and paths: `grep -rn "<old>" CLAUDE.md .claude kb/README.md kb/tasks/_template.md kb/templates.md guide/cheat-sheet.md` returns nothing that should have changed;
   - `.claude/settings.json` and `.claude/hooks/guard_config.json` parse: `sh .claude/scripts/py.sh -m json.tool <file>`;
   - frontmatter of each touched skill and agent: read it back, `---` on both ends, `name` and `description` present, only fields that Claude Code documents;
   - what only a new session can show (new or renamed skills and agents, settings, hooks): give the exact test, meaning the command to type and the expected behaviour.
7. **Record.** Append an entry to `.claude/CHANGELOG.md`.
8. **Cheat sheet.** If commands, arguments, the `/task` flow, agents, file locations or guardrails changed: update `guide/cheat-sheet.md` to match.
9. **Report** (the developer's language): what changed per file, how it was verified, what to test in a new session.

## Reference map

| If you change | Also check |
|---|---|
| A skill's name, arguments or output | `CLAUDE.md` §Workflow, `kb/README.md` §Who writes what, other skills that mention it (`jira-intake` is called by task, daily-prep, demo-prep and checkup), the cheat sheet, `README.md` |
| An agent's name, role, model, tools or skills | The task skill (`SKILL.md` and `publish.md`), `CLAUDE.md` §Workflow, `kb/README.md`, `.claude/rules/kb-conventions.md` §Task card, `kb/tasks/_template.md`, the guard and its config where they name an agent, the cheat sheet |
| A task card section, status or header field, or who writes it | `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` (§Status words, §Task card), the task skill §Card header, `kb/process.md` §Jira workflow, `kb_lint.py` and `setup_check.py`, every agent that writes it, checkup, existing cards (a migration) |
| A kb file, label or status word | `kb/README.md`, `kb/templates.md`, `.claude/rules/kb-conventions.md`, `kb_lint.py`, the skills that grep it, `.claude/agents/docs-keeper.md` |
| The plan table (`kb/delivery-plan.md`: columns, the Watched table, the Sprints table) | `jira-intake`, the docs-keeper's intake brief, `kb_lint.py`, the "Next task rule" in the plan header, task skill Step 1, checkup, daily-prep, demo-prep |
| A section name of `kb/repos/_template.md` | Every `kb/repos/<repo>.md`, every agent and skill that names a section (the first paragraphs of the agent files) |
| A git, GitHub or permission rule | `CLAUDE.md` §Hard limits, §Git and §Permissions, `.claude/settings.json`, the guard with its config and tests, `.claude/agents/coder.md`, the task skill (Step 3, `publish.md`, §Stop conditions), `kb/repos/README.md` (protected branches), `kb/environments.md`, the cheat sheet |
| A project value (ticket key, organisation, board, a protected branch) | `CLAUDE.md` §Project, `.claude/hooks/guard_config.json`, `kb/repos/README.md`; a protected branch also the push deny rules of `.claude/settings.json` |
| `.claude/settings.json` at all | `sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py` where clones carry local settings |
| The Jira workflow as the team uses it (a status, a column) | `kb/process.md` §Jira workflow, `jira-intake` (the mismatch rule), the task skill (the moves it names) |
| The team's conventions (branch name, commit subject, pull request template) | `kb/repos/<repo>.md` §Conventions first (the fact lives there), then the docs-keeper's outgoing texts and `guard_config.json` where it holds a pattern |
| The stack knowledge (a trap family, a kind of proof, a checklist item) | `.claude/agents/reviewer.md` (checklist), `planner.md` (rules for the card), `tester.md` (what it may run), `verification-before-completion` (proof table), `systematic-debugging` (families), `.claude/rules/kb-conventions.md` §Risk and proof levels (the signs of `high`: stronger coder, card review). Worked example: `guide/examples/voice-project/agents-and-skills.md` |
| The names or the form of the outgoing text files | The docs-keeper's §Outgoing texts (the owner), the task skill's `publish.md`, `kb/tasks/_template.md` |
| A writing rule | `.claude/rules/writing-style.md`, the skills and agents that write text for the team, `kb/comms.md`, `kb/sent-messages.md` (verbatim, never edited) |

## Never

Do project work in this mode; edit `docs/` or product code; change git identity or run a git command that changes something; delete a file without asking; weaken a guardrail (`CLAUDE.md` §Hard limits, the deny and ask lists of `.claude/settings.json`, the guard and its config, the developer's view of every outgoing text, `docs/` read-only) unless the developer says so explicitly in this session.
