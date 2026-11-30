# Sources index

Purpose: one ID per source, so every fact in `kb/` can cite where it comes from, and one place that says which source wins when two disagree.
Written by: the setup session (first build), `/process-meeting` (new documents), `/checkup` (dates). Last updated: 2026-11-30.

## How to cite

| Source | Cite as | Example |
|---|---|---|

Repo short names: `orchestrator`, `voice-gw`, `backend`, `infra` (full names and paths: `kb/repos/`).

## Priority when sources conflict

1. Code and configuration in the team repositories, at the commit read. Deployed configuration (the configuration service, LiveKit Cloud, AWS) beats the file in the repository for "what runs now".
2. Rules and design records inside the repositories (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/`, `docs/adrs/`, `docs/plans/`).
3. Jira issues: the description is a claim, the acceptance criteria are the ask.
4. Confluence, the newest page first. A page marked proposed or draft is a proposal.
5. Onboarding pages in `docs/` and other personal notes.

Never resolve a conflict silently: log it in `kb/discrepancies.md`.

## Index

| ID | Source | Kind | Read on | State when read | Authoritative for |
|---|---|---|---|---|---|
