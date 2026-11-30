---
name: checkup
description: >-
  Internal checkup for the developer only, nothing that goes out: reads Jira and the
  pull requests, finds contradictions and stale facts in the knowledge base (including
  Confluence pages that changed after they were read), fixes the mechanical ones, moves
  closed items to kb/archive/ so agents read only live facts, tidies docs/ after approval
  (full run only), checks the Claude setup (report only), resolves conflicts with a
  one-question-at-a-time grill, and ends with a short status (sprint, next step,
  blockers, urgent items). A plain question about the status or where things stand is
  answered with the mode `quick`, which changes nothing; the full run is for a request
  to check up, clean or reconcile the knowledge base, in any language.
argument-hint: "[quick | confluence]"
---

# /checkup

Mode: `$ARGUMENTS`. `quick`: Steps 1 and 7 only (status, no fixes, no questions, nothing in `docs/`, no Step 2b: no query to Confluence and no fetch). When you start this skill yourself for a status question, the mode is `quick`. `confluence`: only the Confluence point of Step 2b, one query, then its report (a cheap look at what changed in the team's pages, for the start of a week or before a task that leans on a page). Empty: the full run.
Everything shown to the developer follows `.claude/rules/writing-style.md` §Text the developer reads: words first, the ID in brackets after, never an ID alone.
Reply in the developer's language (`CLAUDE.md` §Always); files in English. Nothing from this skill goes out: no paste-ready blocks, no messages.

## Step 1: gather (read only what is listed)

- Jira, through the `jira-intake` skill for the whole board. Full run: it applies its differences as usual. `quick`: run it as `jira-intake report` (its report-only mode: nothing is written, no agent is launched) and take its list of differences.
- `kb/delivery-plan.md`: assumptions, sprints, milestones, Tasks table, Watched table.
- `kb/tasks/*.md`: the `Status:` line of each (`grep -n "^- Status:" kb/tasks/*.md`).
- `kb/risks.md` rows not `closed`; `kb/open-questions.md` rows not `answered` or `closed`; `kb/actions.md` rows `open`; `kb/backlog.md` rows with Status `open` and Kind `scope-request` or `finding`; `kb/decisions.md` entries with Status `proposed` (`grep -n -B 1 "^- Status: proposed" kb/decisions.md`).
- The latest file in `kb/worklog/` and the meeting files of the last two working days.
- Each repository in `product/`: `git status --porcelain`, `git branch --show-current` and `git log --oneline -5` (read-only). The clone should be clean on its base branch: the work of a task is in its worktree. `git -C product/<repo> worktree list` names the worktrees; for each under `product/task-worktrees/`: `git -C <worktree> status --porcelain`, and the card that names it in its `Worktree:` line (`grep -n "^- Worktree:" kb/tasks/PROJ-*.md`). A worktree no card names, or a card whose worktree is missing, is a finding. For every card in `IN-REVIEW`: the state of its pull request (`gh pr view <number> --repo Acme/<repository> --json state,reviewDecision,statusCheckRollup`).
- The last entries of `.claude/CHANGELOG.md`.

## Step 2: knowledge base consistency

Check and collect findings; do not fix yet.
- Run `python3 -I .claude/scripts/kb_lint.py` first: it checks cell counts, status words, dangling IDs, dashes, file headers, every card against the template and against its plan row, and every Confluence citation against the index (cited and never read; changed after it was read). Its findings are mechanical unless the right fix is unclear.
- Every ID referenced in `kb/` exists in its defining file or in `kb/archive/` (`grep -o -E "\b(NFR|D|Q|X|B|R|TD|BL|S|A)-[0-9]+\b"`). Task IDs are Jira keys: the linter checks that every `Depends on` key is a task or a watched ticket of the plan and that every card has a plan row; other `PROJ-NNN` keys in the text are outside references.
- Task statuses agree between `delivery-plan.md` and the task files (the linter reports a difference). `Status` (ours) against `Jira status`: a mismatch is a finding for the developer with the Jira move that is due (`CLAUDE.md` §Jira); it is never fixed by changing our status to match.
- Every row of a status table has as many cells as its header (a missing cell shifts `Task` and `Status` one column left). A short row is mechanical when the missing cell is clear from the row text.
- Every backlog row with Kind `finding` and Status `open` has a live owner: its `Task` cell lists at least one task (Jira key) whose status in `delivery-plan.md` is `todo`, `in-progress` or `blocked`. Otherwise (empty cell, a name such as `developer`, or only `done` or `dropped` tasks) it is an orphan finding: record it with a suggested owner, the live task whose requirements or area fit, or "none fits".
- Every standing constraint (`kb/requirements.md`) still has its source: the cited file exists in the repository, the cited page is in the Confluence index. A `proposed` row whose source has since been accepted or implemented is a finding.
- `answered` questions have their `Affects` applied; closed blockers and resolved discrepancies are not still cited as open elsewhere.
- A `superseded` decision is not cited as in force; a `dropped` task or requirement is not a dependency of a live one.
- The facts of the table "Facts with copies" below agree between their owner and every copy. When they differ, the owner is presumed right. Only these facts are compared: a general "no fact differs anywhere" check is not run, and the report says so in these words.
- Stale items: `open` or `deferred` questions whose `Send on` is past; `sent` questions without an answer for more than 2 working days; `open` actions past their due date; `proposed` decisions older than 5 working days; `Last updated` older than 7 days on a file whose facts changed. A ticket that will not fit its sprint by the numbers (estimate, hours logged, what is left) is reported in the status, not fixed (`.claude/rules/writing-style.md` §Time and scope).
- Status-table cells that grew into a history (more than two sentences, dated episodes): condensation candidates for Step 4.
- Stale content inside append-only files (`decisions.md`, `worklog/`, `meetings/`): a draft or forward-looking section (for example a Prep or a Reply draft) that still offers or plans something a later file or decision has overtaken. A past record that merely describes what was true then is not stale. Never fix it: it is flag-only (see below).

Facts with copies (run the search, read the hits, compare with the owner):

| Fact | Owner | Find the copies with |
|---|---|---|
| Sprint names, dates and goals | `kb/delivery-plan.md` §Sprints | `grep -rn -E "Sprint [0-9]+" kb --include="*.md"`, without `worklog/` and `meetings/` |
| The commit each repository was read at, and its base branch | `kb/repos/<name>.md` §Facts, row `Read at`; `kb/repos/README.md` | `grep -rn -E "[Rr]ead at" kb` |
| IDs of deployed things: the LiveKit project, AWS accounts, runtime and cluster names | `kb/environments.md` | `grep -rn -E "p_[0-9a-z]{10,}" kb CLAUDE.md`; `grep -rn -E "\b[0-9]{12}\b" kb` |
| Voice mode per environment and the models in use | `kb/voice.md` | `grep -rn -i -w "<mode name>" kb` |
| Limits and counts of the voice channel (concurrent sessions, metrics, agents, workers) | `kb/voice.md`; for what Terraform defines the notes of the infrastructure repository | `grep -rn -i -E "[0-9]+ (concurrent |call-quality )?(sessions\|metrics\|agents\|workers)" kb` |
| Test baseline numbers | `kb/repos/<name>.md` §Baseline | `grep -rn -E "[0-9]+ passed" kb` |
| People: role, team, what each owns | `kb/people.md` | per name of its table: `grep -rn "<name>" kb` |
| Branch, commit and pull request conventions per repository | `kb/repos/<name>.md` §Conventions | `grep -rn -E "feature/PROJ" kb CLAUDE.md .claude/skills .claude/agents` |

Sort each finding into one of four:
- **Mechanical**: one obviously right fix (status sync, a missing `Affects` update the answer fully settles, `Last updated`, a dangling reference to a renamed ID).
- **Needs the developer**: two readings are possible, or the fix changes scope, plan or a decision; also every orphan finding (options: assign to the suggested task, keep `open` without a task, drop). Goes to Step 5.
- **Needs a person in the team**: only somebody else can settle it. Becomes a new Q-NN (`open`, with who it goes to, `Send on` the next working day); `/daily-prep` picks it up.
- **Flag-only**: stale content in an append-only file. No fix, no archive, no grill, no docs-keeper brief. Record each as: file `§Section`, what is stale (one line), where the current fact lives (ID, file or `§Section`).

## Step 2b: are the sources still what was read (full run and the mode `confluence`; not in `quick`)

- Confluence: for every row of `kb/sources/confluence-index.md` whose `Read` is not `no`, compare `Modified` with the page's last-modified date in Confluence (read tools only; CQL `id in (<IDs>)` in batches of up to 50, or for the whole tree `ancestor = {{CONFLUENCE_ROOT_PAGE}} AND lastmodified > "<the time of the header line Last delta check: of the index>"`). A page changed after its `Read` date is stale: list it with its title, the old and the new date, and the kb files that cite it (`grep -rln "CF-<ID>" kb`). Do not re-read here: propose which pages to re-read, level 1 first; the developer decides. New items under the team root since the last check are listed with a proposed level (anything about voice: level 1). Then launch `docs-keeper` with the list: it sets `Modified` (with the time) of the changed rows, adds a row with `Read` `no` for each new item and sets the header line `Last delta check:` to the time of this query; `Read` changes only when a page was read again. The linter then warns at every citation of a page that changed after it was read. In `quick` nothing is written.
- Team repositories: per repository, `git -C product/<repo> fetch origin`, then the number of commits since the commit of the `Read at` row in `kb/repos/<name>.md` §Facts (`git -C product/<repo> rev-list --count <commit>..origin/<base>`) and whether the team's rule files changed (`git -C product/<repo> diff --name-only <commit>..origin/<base> -- CLAUDE.md AGENTS.md .claude .agents`). A changed rule file is named: `kb/repos/<name>.md` may be out of date. The notes are brought up when a task starts in that repository (`/task` Step 1, point Notes); a full run only reports the distance.
- The index and `kb/sources/README.md` are updated by the docs-keeper only after a re-read was done: new `Modified`, new `Read` date, new commit.

## Step 3: setup check (report only)

Run `python3 -I .claude/scripts/setup_check.py` and `python3 -I .claude/hooks/test_guard.py` first: they report missing paths, skills not named in `CLAUDE.md`, agents with a missing skill, broken settings, template wording that came back, and a guard that no longer decides as its table says. Then read `CLAUDE.md`, `kb/README.md` and the frontmatter and file references of `.claude/skills/*/SKILL.md`, `.claude/agents/*.md`, `.claude/rules/*.md`. Report:
- a path, skill, agent or section that is referenced but does not exist;
- skills present in `.claude/skills/` but missing in `CLAUDE.md` §Workflow (user-invocable ones), and the reverse;
- an agent's `skills:` entry without a skill folder;
- two instructions that contradict each other (quote both with `file:line`).
Never edit `.claude/` or `CLAUDE.md` here. For each problem give a ready line for a separate session: `/claude-setup <the problem in one sentence>`.

## Step 4: archive closed items

Move a row or entry to `kb/archive/<same file name>` when all hold:
- its status is closed: questions `answered` or `closed`, actions `done` or `dropped`, discrepancies `resolved` or `noted`, risks `closed`, backlog `done` or `dropped`, decisions `superseded by D-NNN`, requirements `dropped`;
- it was closed 5 or more working days ago (the `Answered` date, the date in the closing note, or the superseding decision's date);
- no live item depends on it: no `open` or `sent` question, `open` risk, `in-progress` or `todo` task or `proposed` decision cites it as still pending.

Also list condensation candidates in live rows of status tables: dated history in a `Next action`, `Resolution` or `Answer` cell that no longer matters (keep the current state and the source, drop the narrative). Append-only files are never condensed.

Archive files: same title with " (archive)", the standard header, the same table columns plus a last column `Archived` (YYYY-MM-DD). Decisions are moved as whole entries, verbatim. Rows are moved verbatim; never edit an archived row. Create a file only when its first row arrives.

Show the full list (archive moves and condensations, one line each) and apply it after one approval from the developer; the developer may exclude items.

## Step 4b: tidy `docs/` (full run only, never in `quick`)

`/checkup` is the only skill that may propose changes to what already lies in `docs/` (`CLAUDE.md` §Permissions). List the folder (`find docs -type f`) and collect candidates:
- duplicates and download leftovers (names such as `SKILL 2.md`, `... (1).md`);
- a file in the wrong place (a transcript outside `docs/meetings/`, a superseded version outside its `archive/` folder);
- a name that hides what the file is;
- a source in `kb/sources/README.md` whose original is missing from `docs/`, and a file in `docs/` that no source row points to.

Show one list: per item the current path, the proposed action (move to, rename to, delete) and the reason in a few words. Apply only what the developer approves, with one shell command per item (each asks for a confirmation). Never change the content of a file. Deleting needs the developer's explicit yes for that item. After a move or rename, update the path in `kb/sources/README.md` and the source extract's `Original:` line through `docs-keeper`.

## Step 5: grill (only conflicts that need the developer)

One question per message, through the AskUserQuestion tool: the conflict in one or two lines with the IDs and files involved, 2 to 4 options, the recommended option first and marked. At most 5 questions per run; the rest are listed in the status as open for the next run.
After each answer, apply it in Step 6. A choice that is a decision in force from now on becomes a D-NNN (`accepted`, Kind `process` or `scope`, Decided by: the developer, Source: "checkup YYYY-MM-DD").

## Step 6: apply

Launch `docs-keeper` with one brief: the mechanical fixes, the approved archive moves and condensations, the grill answers, the new Q-NN rows. Flag-only items never go into the brief. It follows `.claude/rules/kb-conventions.md`. Then check its result yourself: every moved ID is now in `kb/archive/` and gone from the live file, and the ID check of Step 2 passes.

## Step 7: status (the developer's language, at most 15 lines, chat only)

1. **Stage**: the sprint (name, dates, goal), the next sprint review and the next milestone with their dates.
2. **Progress**: tickets of this sprint `done`, `in-review` and left, as counts, with the hours estimated and the hours logged. Where the numbers say a ticket will not fit the sprint, one plain line with the numbers (`.claude/rules/writing-style.md` §Time and scope).
3. **Now**: the task in progress and its status; uncommitted work and the checked-out branch per repository; pull requests in review with what each waits for (review, a red check, a merge).
4. **Next**: the task the "Next task rule" picks, or why none is free and the best alternative.
5. **Blockers**: open B-NN with what each waits for.
6. **Urgent**: P0 and P1 questions not answered (and how long they wait), the developer's overdue to-dos (`kb/actions.md`), Jira moves that are due, pull requests waiting on the developer, `proposed` decisions to accept, scope requests waiting for a decision, the next meeting and the command to run before it.
7. **Health** (full run): stale Confluence pages and repositories that moved on (counts, and the ones a task in progress leans on); what was fixed, archived and condensed; what is still open; orphan findings not settled in the grill (one line each: BL-NN, suggested owner); flag-only items (up to 5, one line each: file §Section, current source; then "+N more"); `/claude-setup` lines for setup problems.

## Never

Write anything that goes out or send anything; write to Jira, Confluence or GitHub; edit code in `product/`, `.claude/` or `CLAUDE.md`; change the content of a file in `docs/`, or move, rename or delete one outside Step 4b and without the developer's approval; touch `docs/` in `quick` mode; change scope, cut or split a ticket on your own (a proposal for the developer is the most); delete a kb row or entry (archive moves it); rewrite or annotate stale content in an append-only file (flag it); change the plan order or a decision without the developer's answer; run a git command that changes something.
