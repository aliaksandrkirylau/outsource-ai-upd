# Example: a realtime voice product

One way this setup was filled in: a realtime voice product (phone calls answered by agents) built by a team on a cloud stack, with a managed media service, a CI server, infrastructure as code and several repositories. It shows what a project adds on top of the stack-neutral core.

Nothing in this folder is loaded by a session: no agent, skill, rule or hook reads it. It is reading material for the developer and for `/claude-setup`. Names of people, the company, hosts, accounts and repositories are not part of it; the repository short names (`orchestrator`, `voice-gw`, `backend`, `infra`) are stand-ins.

| Content | Files | What it shows |
|---|---|---|
| Knowledge base | `kb/areas/voice.md` | An optional deep-dive file for the developer's own area: the outline that project used for its phone channel |
| | `kb/architecture.md` | Sections added to the core skeleton: channels, named flows, state with retention, contracts with auth, the configuration chain |
| | `kb/environments.md` | Cloud account columns, one column per environment, a section for a vendor console, the `Needs` values on that stack |
| | `kb/process.md` | Two deploy paths side by side, and why tables per repository left this file |
| | `kb/sources/README.md` | A source priority list with the project's own layers |
| | `kb/repos/team-skills.md` | Filled rows of the team skills table: what earns `use`, `ask` and `never` |
| Agents and skills | `agents-and-skills.md` | The stack rules a project adds to agents and skills: the reviewer's checklist, the planner's negative criteria, the topics that move the coder to the stronger model, the proof table, the trap families |
| Guard and settings | `guard-and-settings.md` | The cloud module switched on: its configuration, the vendor rules, the allow, ask and deny entries that went with them |

The kb files hold headings and table heads only, because the rows were project facts; the exception is `kb/repos/team-skills.md`, whose rows are neutral stand-ins.

How to use it: read the file that matches the place you are about to fill, take the idea, write your own. To add an area file or stack rules to a project: `guide/adapting.md`.
