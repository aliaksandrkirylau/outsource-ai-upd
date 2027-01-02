# Adapting the setup to your project

This variant is for one engineer inside an existing team. Working alone for a customer, without a tracker and with direct commits: take the branch `main` instead; an own small project without a customer: `variant/personal`. The variants do not merge into each other.

## What this variant assumes

| Condition | Assumed here | Where yours differs |
|---|---|---|
| Team | One developer in the folder; other people own the board, the review and the deploys | A second developer in the same folder is not supported: IDs and status tables have one writer |
| Tracker | Jira owns the task list; a task is a ticket assigned to the developer; Claude only reads | §Another tracker, wiki, chat tool or host |
| Wiki | Confluence, indexed page by page | same section |
| Chat | One chat tool; the developer posts, Claude drafts | same section |
| Code | Several team repositories on GitHub, each with its own rules; one pull request per repository and task | same section |
| Rights | The developer may hold more rights than Claude should use. A guard hook enforces part of the read-only limits; a permission prompt gates every command that publishes | §The guard |
| Estimates | Estimates and sprint dates belong to the team: reported, never acted on | `CLAUDE.md` §Always, `.claude/rules/writing-style.md` §Time and scope |
| Rhythm | A daily and sprints with a review | §Smaller switches |
| Product | None. The core names no technology | §Stack knowledge |

## First setup

Steps 1 to 4 are yours, in an editor and a terminal: in a session, every edit of `CLAUDE.md` and `.claude/` asks, and the settings and the guard refuse identity and remote changes to Claude on purpose.

1. Fill `CLAUDE.md`: every `{{...}}` (the title, the first line, §Project, §Always). Delete the template comment at the top. A value not known yet: `unknown`, and in the first session ask Claude to log the question in `kb/open-questions.md` and write `unknown (Q-NN)`.
2. Fill `.claude/hooks/guard_config.json`: every `{{...}}` takes the value of the same name in §Project (the ticket key, the GitHub organisation). Then correct the lists that ship with defaults: `protected_branches` (with the matching deny rules in `.claude/settings.json`), `team_files`, and `task_branch`, a glob of the task branch names in which `{ticket}` stands for the key. The default `*{ticket}-*` lets any branch that carries the key pass, whatever the convention of `kb/repos/<repo>.md`; a push of another branch is still only asked, with a note.
3. Clone each team repository into `product/<repo>/` (`git clone <url> product/<repo>`; the clone brings its `origin`), set its repo-local identity to the §Project values (`git -C product/<repo> config user.name "<name>"` and `user.email`), then run `sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py`. The same three for every clone added later.
4. Run `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` until it shows no `ERROR` line. It lists the placeholders and the template comment still there, checks the hook wiring, the identity and the local settings of every clone, the names of the agents, LF line ends of the scripts and a working Python, and runs the kb lint. A `WARN` for `ui-kit` stays until you fill or delete that skill.
5. Give each clone a row in `kb/repos/README.md` (cell formats in its header), then ask Claude to read the clone and write `kb/repos/<repo>.md` from `kb/repos/_template.md`.
6. If the repositories ship agent skills: one row per skill in `kb/repos/team-skills.md`, after reading the skill (a `/claude-setup` session). Skills that write to the tracker or to GitHub, publish or deploy are `never`.
7. Fill the knowledge base from what you may read: `kb/overview.md`, `kb/people.md`, `kb/comms.md`, `kb/environments.md` (above all §What Claude may read, and how), `kb/process.md` (correct the status names in §Jira workflow against the board), the first rows of `kb/sources/confluence-index.md` (ask Claude to list the pages under the team root page). Then say "sync with Jira": `jira-intake` fills `kb/delivery-plan.md`. A fact nobody has given yet is `unknown (Q-NN)` with its question, never a guess.
8. Paste a few real messages of yours into `kb/sent-messages.md` (entry format in its header), so the first drafts sound like you. None yet on a new team: leave it empty; drafts then use the default style of `.claude/rules/writing-style.md` §Text for the team and say so.
9. Start a new session and type `/task`.

## The guard

`.claude/hooks/guard.py` checks every shell, file and connector call before it runs; it refuses or asks, never approves. It is wired in `.claude/settings.json` through `$CLAUDE_PROJECT_DIR`, so no path needs filling. A guard that cannot run blocks every guarded call; a command it cannot read is asked.

| You want to | Do this |
|---|---|
| Change a project value (a branch, the ticket key, a file pattern) | Edit `.claude/hooks/guard_config.json`, never `guard.py`. Then `sh .claude/scripts/py.sh .claude/hooks/test_guard.py` and a new session. When `protected_branches` changes, the matching deny rules in `.claude/settings.json` change with it |
| Turn a module on | Two optional modules ship switched off: `.claude/hooks/modules/cloud.py` (cloud command lines: reads pass; a write, a deploy target or a deploy script is refused, and the developer runs it by hand) and `.claude/hooks/modules/shell_deep.py` (deeper reading of shell lines). Add its name to the list `modules` in `guard_config.json` (`"modules": ["cloud"]`), adjust its block there, run the tests, start a new session. A filled cloud block: `guide/examples/voice-project/guard-and-settings.md` |
| Cover a session started inside a clone | Settings load only from the folder a session starts in, so a session started in `product/<repo>/` has neither this folder's lists nor its hook. Start sessions in the working folder. Otherwise run `sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py` after every change of `.claude/settings.json` and after each new clone. It writes the deny and ask lists, the bypass switch, attribution and the guard hook (absolute paths of this folder's `py.sh` and `guard.py`) into each clone's untracked `.claude/settings.local.json`. `--check` and `setup_check.py` report a clone out of sync |
| Repair a broken guard | Symptom: every tool call is refused with a hook error, also the edit that would fix it. Causes: no Python 3.8 or newer on PATH, or a broken guard. In a terminal in the working folder run `sh .claude/scripts/py.sh .claude/hooks/test_guard.py`, fix what it names in `.claude/hooks/`, or `git restore .claude/hooks/` when the folder has its optional local history. Never set `disableAllHooks`. On Claude Code 2.1.295 or later, `"onFailure": "block"` may be added to the hook entry so that a timeout blocks too |
| Change the guard's logic | `/claude-setup`, with the failing case added to `.claude/hooks/test_guard.py` first |

## Another tracker, wiki, chat tool or host

Jira, Confluence and GitHub are named in the files; the project's values are placeholders. A swap is a `/claude-setup` change: its reference map lists the ripple. None of these swaps was run on a real project.

| Swap | What changes |
|---|---|
| Jira for another tracker | The skill `.claude/skills/jira-intake/` (its queries and field names, against the new tracker's read tools); `CLAUDE.md` §Project and the sentences that name Jira; `kb/process.md` §Jira workflow (the status mapping); `kb/delivery-plan.md` (the `Jira status` column); the `Jira` fields of `kb/tasks/_template.md`; `.claude/rules/kb-conventions.md`; `ticket_key` in `guard_config.json` and the task key pattern in `.claude/scripts/kb_lint.py`. Find the rest: `grep -rn -i "jira" CLAUDE.md .claude kb guide` |
| Confluence for another wiki | `CLAUDE.md` §Project; `kb/sources/confluence-index.md` (the ID form `CF-<ID>` and the query for changed pages); the step of `/checkup` that asks what changed, and its mode `confluence`; the citation check in `kb_lint.py`; `kb/sources/README.md` §How to cite. No wiki at all: delete the index, the mode and the check |
| The chat tool | `CLAUDE.md` §Project (the row Chat) and `kb/comms.md`. No skill names a chat tool. A connector for it is optional and read-only: under `connectors` in `guard_config.json` goes the glob of its MCP server name (the part between `mcp__` and the next `__`, not a tool prefix), with the list of extra read verbs or exact read-only tool names as its value. Every other tool of a listed server is refused |
| GitHub for another host | The `gh` commands of `/task` (publish and review), `/daily-prep` and `jira-intake`; `github_org` in `guard_config.json` and the guard's rules for `gh` |

## An area file

When the developer owns an area that needs more depth than `kb/architecture.md` holds, create `kb/areas/<name>.md` with the standard header (`Purpose:`, `Written by:`, `Last updated:`) and headings that follow the questions agents keep asking about the area. The router already knows the path. Add one line to `CLAUDE.md` §Start here through `/claude-setup`. Decisions, open questions and ticket status stay in their own files and are cited by ID. A worked outline: `guide/examples/voice-project/kb/areas/voice.md`.

## Stack knowledge

Agents and skills ship without rules for any language or product. A project adds its own in a `/claude-setup` session, one line per rule, in these slots:

| Slot | Where |
|---|---|
| Card rules, negative criteria | `.claude/agents/planner.md` §Rules for the card |
| Review checklist items | `.claude/agents/reviewer.md` §Checklist, after item 11 (the comment there) |
| May run, never run | `.claude/agents/tester.md`, the comment under §What you may run, and what you may not |
| Topics for the stronger coder model and for a card review | The signs of `high` in `.claude/rules/kb-conventions.md` §Risk and proof levels |
| Kinds of proof | `verification-before-completion` §What counts, rows of the table (the comment below it) |
| Trap families | `systematic-debugging` §Known traps of this project (the comment below the list) |
| Facts of one repository (commands, conventions, traps) | `kb/repos/<repo>.md` §Commands, §Conventions, §Known traps |

| Source | What it gives |
|---|---|
| `guide/examples/voice-project/` | One project's additions, as a worked example: knowledge base files, the slots above filled (`agents-and-skills.md`), guard and settings. Its `README.md` says what each file shows |
| `guide/stack-packs/python-backend/` | A ready pack for a Python backend: conventions, a review checklist, what counts as proof. Its `README.md` says how its lines go into the slots above. The team's rules win and its rule files are never edited from here: take only the lines the team's rules are silent on |

## Optional: a local history of the folder

The folder can be a local git repository, so that a wrong overwrite of a kb file can be seen and undone: remove the template's `.git`, then `git init -b history`. No remote, never published. `.gitignore` keeps `product/`, `docs/`, `outbox/` and `local/` out. Where the folder is a repository, `/worklog` offers a one-line commit at the end of the day. Nothing depends on it, and it is no backup: it lives on the same disk.

## Smaller switches

| Switch | Where |
|---|---|
| The language you talk in | `CLAUDE.md` §Always. Files stay English |
| No daily, no sprint review, no worklog | Delete the skill (`daily-prep`, `demo-prep`, `worklog`) and its row in `CLAUDE.md` §Workflow |
| Models and cost | `model:` in `.claude/agents/*.md`; the escalation rule in the task skill |
| When an agent compacts its context | `autoCompactWindow:` in `.claude/agents/*.md`, in tokens, at least 100000 (Claude Code 2.1.296 or later). It is a threshold, not a hard limit; too low, and the agent compacts again and again and loses details |
| Loop limit (2 blocking rounds) | The task skill |
| The ban on em and en dashes | `.claude/rules/writing-style.md` §Dashes and the dash check in `kb_lint.py` |
| Another kb file | The file with the standard header, a row in `kb/README.md` (both tables), its name in the cell count list of `kb_lint.py` |

## How to change the setup, and what to keep

Open a separate session and type `/claude-setup <problem or change>`: evidence, root cause, proposal with its ripple, your approval, the edit, the checks, an entry in `.claude/CHANGELOG.md`. Test in a new session. One change at a time; `/checkup` afterwards reports dangling references.

Keep these, or know what you give up (`guide/lessons.md`): two checkpoints per task; separate roles (the reviewer never edits code, the tester never takes a report for a proof, only the docs-keeper edits the kb outside a task file); acceptance criteria that name their check; one fact in one place with a source; read-only outside systems; Claude drafts and the developer sends; no AI mark in anything that goes out.

## Known limits

| Limit | What it means for you |
|---|---|
| The guard reads text; it is no sandbox | A test run or a build target executes the code it is given, with your machine's rights. Keep no admin cloud session signed in while agents work; prefer a read-only profile |
| A session in the cloud, over SSH or on another machine loads none of this | Start such a session only knowing that the limits are prose there |
| Nothing watches a pull request | Review remarks and a red check are read when you type `/task review PROJ-NNN`; `/daily-prep` lists your open pull requests with their checks |
| The card is compared with the ticket only by you | Read the criteria at checkpoint 1 against the ticket |
| No flow for a ticket the team drops mid-task | The plan row takes `dropped`; the worktree and the branch are yours to remove |
| After a squash merge git refuses to delete the task branch without force | Claude reports it and never forces: delete the branch yourself |
| A wiki page that changed is flagged, never re-read by itself | Re-read the pages `/checkup` lists; page comments and pages outside the team root are not seen |
| Every status change of a card is a short docs-keeper run | Several agent runs per ticket beyond the build: the price of one writer per kb file |
| No unattended run | Both checkpoints and every publish need a person. A background job, if you add one, gets fixed allow rules per tool and write place, never a looser permission mode |
| Never run on a real project | A tracker other than Jira, a host other than GitHub, two developers in one folder |
