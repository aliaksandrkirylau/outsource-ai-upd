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
| `CLAUDE.md` (this folder) | `product/`, including its `CLAUDE.md` (owned by the code tasks) |
| `.claude/settings.json`, `.claude/rules/` | `docs/` |
| `.claude/agents/`, `.claude/skills/`, `.claude/scripts/`, `.claude/hooks/` | kb facts: requirements, decisions, questions, risks, backlog, plan, tasks, worklog, meetings, sources, architecture |
| `kb/README.md`, `kb/tasks/_template.md`, `kb/templates.md` (structure only) | `outbox/` |
| `.claude/CHANGELOG.md` | |
| The cheat sheet: `guide/cheat-sheet.md` | |

- Outside this folder (`~/.claude/` user settings, auto-memory): only with the developer's explicit consent (`CLAUDE.md` §Permissions).
- A change of kb structure (a header label, a status word, a section name) also needs a migration of existing kb files that use it. Propose it as part of the change, with the file list; apply it only on approval.
- A workflow policy that agents must respect (who decides what, what is allowed) may deserve a D-NNN in `kb/decisions.md`. Propose the entry; write it only on approval.

## Steps

1. **Understand.** Restate the request in one or two lines. For a problem: what was expected, what happened, which command, agent or step. If the evidence is missing (transcript excerpt, the file the bad output went to), ask for it. Never fix from a guess.
2. **Inventory.** Read `CLAUDE.md`, the files the request concerns, `.claude/CHANGELOG.md`, and grep `.claude/`, `CLAUDE.md` and `kb/README.md` for every name the change touches (skill, agent, section label, status word, path). Use the reference map below.
3. **Root cause** (for a problem). Name the instruction that produced the behaviour, or the one that is missing, with `file:line`. Classify: wrong instruction; two files that conflict; an instruction too vague; a rule that exists but nothing checks; a workflow step that is missing; a model too weak for the step; a Claude Code mechanic (frontmatter field, tool list, model, rule `paths`, permission, hook).
4. **Propose** (the developer's language) and wait for approval: the cause; the change per file with the key lines before and after; the ripple (other files that must follow); what could break. Prefer a mechanical check to more prose: a permission rule or a hook first, then a check in `kb_lint.py` or `setup_check.py`, and an instruction only when neither can carry the rule. For any Claude Code feature you are not certain of (frontmatter field, hook, permission syntax, model name), check the official docs at code.claude.com/docs or ask the `claude-code-guide` agent first. Never invent a field.
5. **Apply.** Minimal edits in the style of the existing files: same frontmatter fields, section shapes, character-exact labels. No em or en dashes. A new rule that came from a real mistake carries one wrong and one right example beside it.
6. **Verify** (`verification-before-completion`), on every touched file:
   - old names and paths: `grep -rn "<old>" CLAUDE.md .claude kb/README.md kb/tasks/_template.md kb/templates.md guide/cheat-sheet.md` returns nothing that should have changed;
   - no em or en dashes: `sh .claude/scripts/py.sh -c "import sys; [print(f) for f in sys.argv[1:] if any(c in open(f).read() for c in '\u2013\u2014')]" <files>` prints nothing;
   - `.claude/settings.json` parses: `sh .claude/scripts/py.sh -m json.tool .claude/settings.json`; `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` reports nothing new; after a change to the commit check, `sh .claude/scripts/py.sh .claude/hooks/test_commit_check.py` passes; after a change to `checks.py`, `sh .claude/scripts/py.sh .claude/scripts/test_checks.py` passes;
   - frontmatter of each touched skill and agent: read it back, `---` on both ends, `name` and `description` present, only fields that Claude Code documents;
   - what only a new session can show (new or renamed skills and agents, settings): give the exact test, meaning the command to type and the expected behaviour.
7. **Record.** Append an entry to `.claude/CHANGELOG.md`.
8. **Cheat sheet.** If commands, arguments, the `/task` flow, agents, file locations or guardrails changed: update `guide/cheat-sheet.md` to match.
9. **Report** (the developer's language): what changed per file, how it was verified, what to test in a new session.

## Reference map

| If you change | Also check |
|---|---|
| A skill's name, arguments or output | `CLAUDE.md` §Workflow, `kb/README.md` §Who writes what, other skills that mention it, the cheat sheet |
| An agent's name, role, model, tools or skills | `.claude/skills/task/SKILL.md` Steps 2 to 7, `CLAUDE.md` §Workflow, `kb/README.md`, section owners in `kb/tasks/_template.md`, the cheat sheet |
| A task card section, header field or status | `kb/tasks/_template.md`, `.claude/rules/kb-conventions.md` §Task card, `.claude/scripts/kb_lint.py`, every agent that writes it, the task skill (§Resuming a task), existing `kb/tasks/*.md` |
| A kb file, label or status word | `kb/README.md`, `kb/templates.md`, `.claude/rules/kb-conventions.md`, `.claude/scripts/kb_lint.py` (table list, status words, ID prefixes), skills that grep it (daily-prep, process-meeting, worklog, demo-prep, checkup), `.claude/agents/docs-keeper.md` |
| A git or permission rule | `CLAUDE.md` §Git and §Permissions, `.claude/settings.json`, `.claude/hooks/commit_check.py` and its tests, `run_commit_check.sh`, `.claude/agents/coder.md`, task skill §Stop conditions and Step 7 |
| A writing rule | `.claude/rules/writing-style.md`, the skills that write customer text (worklog, daily-prep, demo-prep, process-meeting), `kb/sent-messages.md` (tone reference, verbatim, never edited) |

## Never

Do project work in this mode; edit `docs/` or product code; change git identity or run a git command that changes something; delete a file without asking; weaken a guardrail (git, customer communication, `docs/` read-only, asking before outward actions) unless the developer says so explicitly in this session.
