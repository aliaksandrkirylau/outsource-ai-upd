# Claude Code setup changelog

Purpose: what changed in the Claude Code setup (CLAUDE.md, agents, skills, rules, hooks, scripts, settings, kb structure rules) and why, so a setup session knows the history.
Written by: `/claude-setup`. Last updated: 2026-11-30.

Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:` (how it was or should be checked).

### 2026-11-30: template baseline

Why: the setup starts from the outsource-ai-upd template: one developer, no tracker, time and materials, two checkpoints per task, commit and push after the developer's accept. A task card has one writer per field and is resumed at its status in any session. A case no source covers is an `(assumed)` criterion whose question is logged at approval; a remark at checkpoint 2 rewrites the criterion it changes; the day report's line for a task is written after the accept, and only `/worklog` sets the hours. The product repository is set up by the developer by hand (`README.md` §Start a project). Why each rule exists: `guide/lessons.md`.
Files: `CLAUDE.md`, `.claude/settings.json`, `.claude/rules/`, `.claude/agents/`, `.claude/skills/`, `.claude/hooks/` (`commit_check.py` and its tests), `.claude/scripts/` (`kb_lint.py`, `kb_section.py`, `setup_check.py`), `kb/` skeleton, `guide/`.
Test: `python3 -I .claude/scripts/kb_lint.py` prints `kb lint: clean` on the empty skeleton (it also checks plan cells and assumed criteria); `python3 -I .claude/scripts/setup_check.py` on the unfilled template reports only the placeholders and `TEMPLATE` comments; `python3 -I .claude/hooks/test_commit_check.py` passes. In a new session `/checkup quick` gives a status and changes no file.
