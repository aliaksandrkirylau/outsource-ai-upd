# Claude Code setup changelog

Purpose: what changed in the Claude Code setup (CLAUDE.md, agents, skills, rules, hooks, settings, kb structure rules) and why, so a setup session knows the history.
Written by: `/claude-setup`. Last updated: 2026-11-30.

Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:` (how it was or should be checked).

### 2026-11-30: template baseline

Why: the setup starts from the existing-team variant of the template: one engineer inside a team with Jira, Confluence, several repositories and pull requests. The tracker, the wiki and the chat are read-only.
A task runs in its own worktree and goes out as a pull request after the developer accepted the result and saw the exact outgoing texts; every publishing command shows the permission prompt. Why each rule exists: `guide/lessons.md`.
A gap the code must handle that no source covers is a criterion marked `(assumed)` whose question is logged once the card is approved; a remark that changes a criterion rewrites it in the card. Worklog bullets of a task are written when its pull requests open and when they merge; hours stay with `/worklog`. The start steps put the by-hand part first (values, clones, repo-local identity, clone settings), then the setup check, which also reports the template comment of `CLAUDE.md` and agent skills that do not exist.
Files: `CLAUDE.md`, `.claude/settings.json`, `.claude/hooks/`, `.claude/rules/`, `.claude/agents/`, `.claude/skills/`, `.claude/scripts/`, `kb/` skeleton, `guide/`.
Test: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on the empty skeleton; `python3 -I .claude/hooks/test_guard.py` passes; after the start steps of `README.md`, `python3 -I .claude/scripts/setup_check.py` shows no ERROR. In a new session `/checkup quick` gives a status and changes no file.
