# Team skills: one verdict per skill

Purpose: the one table that says which skills of the team repositories Claude may run from this working folder. The guard `.claude/hooks/guard.py` reads the columns `Skill` and `Verdict` on every Skill call; the notes `kb/repos/<name>.md` §Team rules for agents cite this file and hold no verdict of their own.
Written by: `/claude-setup` only (a change of this file asks the developer in every session: it is part of the guard). Last updated: 2026-11-30.

- `use`: the skill runs without a question. `ask`: the developer is asked every time. `never`: the call is refused.
- A skill of a team repository that has no row here asks. `.claude/scripts/setup_check.py` reports a skill folder without a row and a row without a folder.
- The skills marked `never` are refused by the guard whatever this table says: its own list `SKILL_NEVER` is the floor, and the setup check reports a row that disagrees with it. This table can add a `never`, it cannot lift one.
- `Works in an agent`: the five agents of this folder have no connector tools (Jira, Confluence, Slack). A skill that needs one works in the main session only, and there only under the connector's names of the desktop app; the team's skills name them as the terminal client does (`mcp__claude_ai_Atlassian__...`).
- A skill of a clone is listed to Claude under its plain name; the name carries the prefix `product/<repo>:` only when two repositories, or a repository and this folder, hold a skill of the same name. The verdict is the same with and without the prefix.
- A skill the developer types as a slash command does not pass the guard's Skill check: the commands the skill then runs are judged one by one.
- Source of every row: the skill's `SKILL.md` in the clone (`<repo>:.agents/skills/<skill>/SKILL.md`, in infra `infra:.claude/skills/<skill>/SKILL.md`), with the date of the reading.

<!-- EXAMPLE ROWS. The table of the reference project held one row for each of about 65 team skills. Replace these rows by the skills of your own team repositories (`ls product/*/.agents/skills product/*/.claude/skills`), read each `SKILL.md` before giving a verdict, and keep the floor `SKILL_NEVER` in `.claude/hooks/guard.py` in line with the `never` rows. -->

<!-- EXAMPLE ROWS. The table of the reference project held one row for each of about 65 team skills. Replace these rows by the skills of your own team repositories (`ls product/*/.agents/skills product/*/.claude/skills`), read each `SKILL.md` before giving a verdict, and keep the floor `SKILL_NEVER` in `.claude/hooks/guard.py` in line with the `never` rows. -->

| Skill | Repositories | Verdict | Works in an agent | Why |
|---|---|---|---|---|
| `run-unit-tests` | orchestrator, voice-gw | use | yes | The unit suite or one file through the team's wrapper |
| `run-pre-commit` | orchestrator, voice-gw | use | yes | The pre-commit hooks on given files; the formatters rewrite files |
| `code-review` | backend | use | yes | Read-only review of a diff. A skill that shares its name with a Claude Code built-in: inside the repository the repository's one is meant |
| `log-forensics` | backend | use | yes | Reference for tracing by correlation ID. A log query it leads to is judged as its own command |
| `pr-list` | orchestrator, voice-gw | use | yes | Lists pull requests with `gh`; prints only |
| `pr-review` | orchestrator, voice-gw | ask | yes | Reviews a pull request and offers to post comments; the posting is the developer's |
| `jira-list` | orchestrator, voice-gw | ask | no | Reads Jira through the connector; works in the main session only |
| `cold-start-test` | orchestrator | ask | yes | Calls a deployed runtime on dev; needs a signed-in cloud session |
| `micro-plan` | orchestrator, voice-gw | ask | yes | Writes a plan file into the repository; only when the task card names it |
| `run-evals` | orchestrator, voice-gw | ask | yes | Runs the offline evals; some suites call a model and cost money |
| `config-sync` | orchestrator | ask | yes | Compares and rewrites config files; the developer reads the diff |
| `search-logs` | orchestrator, voice-gw | ask | yes | Reads logs of deployed systems, prod included; needs a signed-in cloud session |
| `add-agent` | orchestrator | ask | yes | Scaffolds a new agent in the repository: many files at once |
| `integration-testing` | backend | ask | yes | Calls deployed systems on dev |
| `jira-status` | orchestrator, voice-gw | never |  | Writes to Jira: creates, moves or comments on a ticket. Jira is read-only here; the text is drafted for the developer |
| `jira-comment` | orchestrator, voice-gw | never |  | Writes to Jira: creates, moves or comments on a ticket. Jira is read-only here; the text is drafted for the developer |
| `jira-create` | orchestrator, voice-gw | never |  | Writes to Jira: creates, moves or comments on a ticket. Jira is read-only here; the text is drafted for the developer |
| `team-bug` | orchestrator | never |  | Writes to Jira: creates, moves or comments on a ticket. Jira is read-only here; the text is drafted for the developer |
| `team-bug-triage` | orchestrator | never |  | Writes to Jira: creates, moves or comments on a ticket. Jira is read-only here; the text is drafted for the developer |
| `pr-create` | orchestrator, voice-gw | never |  | Pushes the branch and opens a pull request. Here that is `/task` Step 7, after the developer approved the exact texts |
| `implement` | orchestrator, voice-gw | never |  | Builds from a plan file, commits through the team's own scripts and offers `pr-create`, past the approvals of this folder |
| `db-bridge` | orchestrator | never |  | Creates a pod and a tunnel into a stage or prod data store |
| `deploy-agent` | orchestrator | never |  | Deploys an agent; runs a release end to end |
| `team-release` | orchestrator | never |  | Deploys an agent; runs a release end to end |
| `voice-call-suite` | orchestrator | never |  | Places simulated calls against dev and asks to run outside the sandbox with all permissions. LiveKit Cloud is read-only here |
