# Sources index

<!-- EXAMPLE: the priority list one project wrote into kb/sources/README.md, with its own layers. The core file ships the generic order. -->

## Priority when sources conflict

1. Code and configuration in the team repositories, at the commit read. Deployed configuration (the configuration service, the media service's console, the cloud account) beats the file in the repository for "what runs now".
2. Rules and design records inside the repositories (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/`, `docs/adrs/`, `docs/plans/`).
3. Jira issues: the description is a claim, the acceptance criteria are the ask.
4. Confluence, the newest page first. A page marked proposed or draft is a proposal.
5. Onboarding pages in `docs/` and other personal notes.

What it shows: a second level inside "code" (what is deployed against what is committed), and the team's design records as a layer of their own above the tracker.

Repository short names of that project, as used in every citation: `orchestrator`, `voice-gw`, `backend`, `infra`.
