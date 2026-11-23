# Claude Code setup changelog

Purpose: what changed in the Claude Code setup (CLAUDE.md, agents, skills, rules, settings, kb structure rules) and why, so a setup session knows the history.
Written by: `/claude-setup`. Last updated: 2026-11-23.

Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:` (how it was or should be checked).

### 2026-11-23: template baseline

Why: the setup starts from the outsource-ai-upd template: one developer, no tracker, time and materials, direct commits after the developer's accept. Why each rule exists: `guide/lessons.md`.
Files: `CLAUDE.md`, `.claude/settings.json`, `.claude/rules/`, `.claude/agents/`, `.claude/skills/`, `.claude/scripts/kb_lint.py`, `kb/` skeleton, `guide/`.
Test: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on the empty skeleton. In a new session `/checkup quick` gives a status and changes no file.
