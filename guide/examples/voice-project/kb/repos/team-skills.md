# Team skills

<!-- EXAMPLE: rows of kb/repos/team-skills.md as one project filled it. The skill names are neutral stand-ins of the same shape as the team's own.
     The core file ships the empty table. -->

What the rows show: a verdict follows from what a skill writes or reaches, not from its name. Reading and local checks are `use`; anything that costs money, reaches a deployed system or writes many files is `ask`; anything that writes to the tracker or GitHub, publishes or deploys is `never`.

| Skill | Repositories | Verdict | Why |
|---|---|---|---|
| `run-unit-tests` | orchestrator, voice-gw | use | The unit suite or one file through the team's wrapper |
| `run-pre-commit` | orchestrator, voice-gw | use | The pre-commit hooks on given files; the formatters rewrite files |
| `pr-list` | orchestrator, voice-gw | use | Lists pull requests; prints only |
| `log-forensics` | backend | use | Reference for tracing by correlation ID. A log query it leads to is judged as its own command |
| `run-evals` | orchestrator, voice-gw | ask | Runs the offline evals; some suites call a model and cost money |
| `search-logs` | orchestrator, voice-gw | ask | Reads logs of deployed systems, production included; needs a signed-in cloud session |
| `micro-plan` | orchestrator, voice-gw | ask | Writes a plan file into the repository; only when the task card names it |
| `jira-comment` | orchestrator, voice-gw | never | Writes to the tracker, which is read-only here; the text is drafted for the developer |
| `pr-create` | orchestrator, voice-gw | never | Pushes the branch and opens a pull request. Here that is the publish step of `/task`, after checkpoint 2 |
| `implement` | orchestrator, voice-gw | never | Builds from a plan file and commits through the team's own scripts, past the checkpoints of this folder |
| `deploy-agent` | orchestrator | never | Runs a release end to end |
| `voice-call-suite` | orchestrator | never | Places simulated calls against a deployed environment and asks to run outside the sandbox |
