---
name: claude-setup
description: >-
  Setup mode: the session works only on the project's Claude Code setup (CLAUDE.md,
  agents, skills, rules, settings, kb structure rules, the cheat sheet), not on the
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
| `CLAUDE.md` (this folder) | The team repositories in `product/`, including their `CLAUDE.md`, `AGENTS.md` and `.claude/` (owned by the team) |
| `.claude/settings.json`, `.claude/hooks/`, `.claude/rules/`; with them the two places that carry the limits to sessions started elsewhere: the guard hook entries in `~/.claude/settings.json`, and the untracked `product/<repo>/.claude/settings.local.json` of each clone, written only by `.claude/scripts/sync_clone_settings.py` | `docs/` |
| `.claude/agents/`, `.claude/skills/`, `.claude/scripts/` | kb facts: constraints, decisions, questions, risks, backlog, plan, tasks, worklog, meetings, sources, and the content files (overview, people, glossary, architecture, voice, environments, process, repos) |
| `kb/README.md`, `kb/tasks/_template.md`, `kb/repos/_template.md`, `kb/templates.md` (structure only) | `outbox/`, `local/` |
| `.claude/CHANGELOG.md` | |
| The manual: `guide/cheat-sheet.md`, `README.md`; a new row in `guide/lessons.md` when a change came from a real problem | |

- A limit is never loosened in passing. A change to the deny or ask lists of `.claude/settings.json` or to `.claude/hooks/guard.py` names, in the proposal, every limit of `CLAUDE.md` §Hard limits it touches, and adds or changes the matching cases in `.claude/hooks/test_guard.py`.

- Outside this folder (`~/.claude/` user settings, auto-memory): only with the developer's explicit consent (`CLAUDE.md` §Permissions).
- A change of kb structure (a header label, a status word, a section name) also needs a migration of existing kb files that use it. Propose it as part of the change, with the file list; apply it only on approval.
- A workflow policy that agents must respect (who decides what, what is allowed) may deserve a D-NNN in `kb/decisions.md`. Propose the entry; write it only on approval.

## Steps

1. **Understand.** Restate the request in one or two lines. For a problem: what was expected, what happened, which command, agent or step. If the evidence is missing (transcript excerpt, the file the bad output went to), ask for it. Never fix from a guess.
2. **Inventory.** Read `CLAUDE.md`, the files the request concerns, `.claude/CHANGELOG.md`, and grep `.claude/`, `CLAUDE.md` and `kb/README.md` for every name the change touches (skill, agent, section label, status word, path). Use the reference map below.
3. **Root cause** (for a problem). Name the instruction that produced the behaviour, or the one that is missing, with `file:line`. Classify: wrong instruction; two files that conflict; an instruction too vague; a Claude Code mechanic (frontmatter field, tool list, model, rule `paths`, permission, hook).
4. **Propose** (the developer's language) and wait for approval: the cause; the change per file with the key lines before and after; the ripple (other files that must follow); what could break. For any Claude Code feature you are not certain of (frontmatter field, hook, permission syntax, model name), check the official docs at code.claude.com/docs or ask the `claude-code-guide` agent first. Never invent a field.
5. **Apply.** Minimal edits in the style of the existing files: same frontmatter fields, section shapes, character-exact labels. No em or en dashes.
6. **Verify** (`verification-before-completion`), on every touched file:
   - after a change of the deny or ask lists or of the hook entries: `python3 -I .claude/scripts/sync_clone_settings.py` (it asks; it rewrites the local settings of the clones), and the same hook entries in `~/.claude/settings.json`;
   - `python3 -I .claude/scripts/setup_check.py` prints `setup check: clean` (missing paths, skills and agents, settings, the user file and the clone files in sync, template wording); `python3 -I .claude/hooks/test_guard.py` passes; `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean`;
   - a change of the guard is made in a copy outside `.claude/hooks/` and put in place only with `python3 -I .claude/scripts/install_guard.py <copy>`, which runs the test table against the copy first and keeps the running guard as `local/guard.last-good.py`: the live guard blocks every call when it is broken. New cases go into `.claude/hooks/test_guard.py` or `test_guard_recheck.py` before the guard is changed;
   - old names and paths: `grep -rn "<old>" CLAUDE.md .claude kb/README.md kb/tasks/_template.md kb/templates.md guide/cheat-sheet.md` returns nothing that should have changed;
   - no em or en dashes: `python3 -c "import sys; [print(f) for f in sys.argv[1:] if any(c in open(f).read() for c in '\u2013\u2014')]" <files>` prints nothing;
   - `.claude/settings.json` parses: `python3 -m json.tool .claude/settings.json`;
   - frontmatter of each touched skill and agent: read it back, `---` on both ends, `name` and `description` present, only fields that Claude Code documents;
   - what only a new session can show (new or renamed skills and agents, settings): give the exact test, meaning the command to type and the expected behaviour.
7. **Record.** Append an entry to `.claude/CHANGELOG.md`.
8. **Cheat sheet.** If commands, arguments, the `/task` flow, agents, file locations or guardrails changed: update `guide/cheat-sheet.md` to match.
9. **Report** (the developer's language): what changed per file, how it was verified, what to test in a new session.

## Reference map

| If you change | Also check |
|---|---|
| A skill's name, arguments or output | `CLAUDE.md` §Workflow, `kb/README.md` §Who writes what, other skills that mention it (`jira-intake` is called by task, daily-prep, demo-prep and checkup), the cheat sheet, `README.md` |
| An agent's name, role, model, tools or skills | `.claude/skills/task/SKILL.md` Steps 2 to 8, `CLAUDE.md` §Workflow, `kb/README.md`, section owners in `kb/tasks/_template.md`, the cheat sheet |
| A task card section or task status | `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Status words (and the card to plan-row line under it), `.claude/scripts/kb_lint.py` (`TASK_STATUS`, the plan statuses), `CLAUDE.md` §Jira (the status mapping), every agent that writes it, the task skill, checkup, existing `kb/tasks/*.md` |
| A kb file, label or status word | `kb/README.md`, `kb/templates.md`, `.claude/rules/kb-conventions.md`, `.claude/scripts/kb_lint.py` (status tables, cell-count list, ID prefixes, the plan check, the Confluence citation check), skills that grep it (daily-prep, process-meeting, worklog, demo-prep, checkup, jira-intake), `.claude/agents/docs-keeper.md` |
| The plan table (`kb/delivery-plan.md`: columns, the Watched table, the Sprints table) | `.claude/skills/jira-intake/SKILL.md`, the docs-keeper's intake brief, `kb_lint.py` (`check_plan`), the "Next task rule" text in the plan header, task skill Step 1, checkup, daily-prep, demo-prep |
| A section name of `kb/repos/_template.md` | Every `kb/repos/<name>.md`, and every agent and skill that names a section (Commands, Baseline, Conventions, Do not touch, Known traps, Team rules for agents) |
| A git, GitHub or permission rule | `CLAUDE.md` §Hard limits, §Git and §Permissions, `.claude/settings.json` (deny, ask, attribution), `.claude/hooks/guard.py` and `test_guard.py`, `~/.claude/settings.json` and the clone files through `.claude/scripts/sync_clone_settings.py`, `.claude/agents/coder.md`, task skill Steps 3, 7, 8 and §Stop conditions, `kb/repos/README.md` (protected branches), `kb/environments.md` §What Claude may read, and how, the cheat sheet §Guardrails |
| The Jira workflow as the team uses it (a status, a column) | `CLAUDE.md` §Jira, `kb/process.md` §Jira workflow, `jira-intake` (the mismatch rule), task skill (the moves it names) |
| The team's conventions (branch name, commit subject, trailer, pull request template) | `kb/repos/<name>.md` §Conventions and `kb/repos/README.md` first (the fact lives there), then `CLAUDE.md` §Git, the docs-keeper's outgoing texts, `guard.py` (`COMMIT_SUBJECT`, `TEAM_TRAILER`), `settings.json` (`attribution`) |
| The stack knowledge (a new trap family, a new kind of proof, a checklist item) | `.claude/agents/reviewer.md` (checklist), `planner.md` (negative criteria), `tester.md` (what it may run), `verification-before-completion` (proof table), `systematic-debugging` (families), task skill Step 4 (the stronger-model topics) |
| A header field of the task card, or who writes it | `.claude/skills/task/SKILL.md` §Card header, `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Task card, `kb/README.md` §Who writes what, the agent files, existing cards (a migration), `.claude/scripts/kb_lint.py` (`check_card`) and `setup_check.py` (`check_roles` compares the skill with the template) |
| The verdict on a team skill, or a skill the team added or removed | `kb/repos/team-skills.md` only (the guard reads it; the notes `kb/repos/<name>.md` describe a skill and hold no verdict), the floor `SKILL_NEVER` in `guard.py`, the skill cases of `test_guard.py`; `setup_check.py` reports a skill folder without a row |
| The name of an agent | also `PIPELINE_AGENTS` and `READ_ONLY_AGENTS` in `guard.py` (the guard holds an agent to its role by that name) and the role cases of `test_guard.py` |
| The form of an approval or of an outgoing text file | `.claude/skills/task/SKILL.md` Step 7, the docs-keeper's §Outgoing texts, `kb/tasks/_template.md`, `guard.py` (`unapproved`, the `Approved:` line an agent may not write), the approval cases of `test_guard.py`, `CLAUDE.md` §Git |
| What an agent reads when it starts | The first paragraph of each agent file (sections by role through `.claude/scripts/kb_section.py`), the section names of `kb/repos/_template.md`, the allow rule for the script in `.claude/settings.json` |
| A writing rule | `.claude/rules/writing-style.md`, the skills and agents that write text for the team (worklog, daily-prep, demo-prep, process-meeting, the docs-keeper's outgoing texts), `kb/sent-messages.md` (tone reference, verbatim, never edited) |

## Never

Do project work in this mode; edit `docs/` or product code; change git identity or run a git command that changes something; delete a file without asking; weaken a guardrail (`CLAUDE.md` §Hard limits, the deny and ask lists of `.claude/settings.json`, `.claude/hooks/guard.py`, the approval of outgoing texts, `docs/` read-only) unless the developer says so explicitly in this session.
