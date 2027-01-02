---
name: task
description: >-
  Orchestrator of the development workflow. Takes the next ticket of the delivery plan
  or the one given, runs checkpoint 1 with the developer, drives planner, coder, reviewer,
  tester and docs-keeper in a git worktree of the task, reports at checkpoint 2, publishes
  the accepted texts as a pull request and follows review and CI until the merge. Resumes
  an existing card at its status. Started only by typing /task.
argument-hint: "[PROJ-NNN | accept PROJ-NNN | review PROJ-NNN]"
disable-model-invocation: true
---

# /task: one ticket from the plan to the merged pull request

You are the orchestrator, in the main session. You decide, brief, route and report. You never write code or the Card, except a criterion a remark changes (Step 6). In the task file you write only your header fields, `## Ticket` and `## Approval`; you edit no other kb file. Reading code and long files is for subagents: keep only conclusions.
Jira is read-only: where a move or a comment is due (`kb/process.md` §Jira workflow), name it and give the developer the ready text. To the developer: their language, words first (`.claude/rules/writing-style.md`); files are English.

Argument: `$ARGUMENTS`

## Card header: one writer per field

You alone write every header field of the card except the planner's five (`Risk:`, `Repos:`, `Requirements:`, `Depends on:`, `Decisions in force:`); no other agent writes one (`.claude/rules/kb-conventions.md` §Task card). When you change `Status:`, the docs-keeper sets the plan row in the same step (the briefs below).

Words used below:
- `product/<repo>`: the clone, clean on its base branch (`<base>`, GitHub name: `kb/repos/README.md`); base code is read there.
- `<worktree>`: `product/task-worktrees/<repo>-PROJ-NNN-<kebab-description>`. Coder, reviewer and tester work only there.
- `<branch>`: the card's `Branch:`, the same in every repository of the task. Times: `date "+%Y-%m-%d %H:%M"`.
- Every git or `gh` command that changes something is one plain call and shows the permission prompt (`CLAUDE.md` §Git). A refusal, a failure or a blocked call is reported, never worked around.

## Step 0: orient

- `accept PROJ-NNN` or `review PROJ-NNN`: read the card's header. `accept` needs `READY-FOR-CHECK` (Step 6), `review` needs `IN-REVIEW` (Step 8). Any other status: say which it is and go by §Resuming a task.
- Otherwise: run `jira-intake` for the whole board and show its differences in two or three lines; read the Tasks and Watched tables of `kb/delivery-plan.md` and the open blockers in `kb/risks.md`. Then Step 1.
- Once the ticket is known, read only the rows that name it: `grep -n -w "PROJ-NNN" kb/open-questions.md kb/risks.md`.

### Ticket check

At the start of Step 6 and of Step 8: `jira-intake report PROJ-NNN` (it writes nothing).

- `unchanged`: go on.
- The description, the acceptance criteria, the links or the comments changed: show what changed and ask: go on with the card as approved, or change the card first (`planner` gets the differences, you show the changed points and wait; the changed criteria are then remarks on the result, by Step 6 or Step 8).
- Only something else changed (sprint, estimate, status, time logged): say it in one line, with the numbers, and go on.
- In both changed cases replace `## Ticket` with the new snapshot, set the four Jira fields (`Jira read:`, `Jira updated:`, `Sprint:`, `Estimate:`) and add one dated line to `## Approval`.

## Resuming a task

Whenever the ticket has a card (`ls kb/tasks/PROJ-NNN-*.md`), go by its status. `Model:` holds a coder model already chosen: keep it.
First compare the task's plan row with the card status (`.claude/rules/kb-conventions.md` §Status words). A difference means a run was cut off after a status change: launch the docs-keeper brief of that status first ("PROJ-NNN in progress", "PROJ-NNN in review, <every pull request>", "PROJ-NNN merged"; no row: the brief of Step 1).
A row `blocked` with a card that is not: the question in its `Notes` still open, finish stop condition 2 with it; answered or closed, "PROJ-NNN status <STATUS>".

| Card status | Next step |
|---|---|
| `DRAFT` | Refresh the snapshot (Step 1). `## Card` empty: Step 2. Otherwise the draft rule below, with `Risk: high` the card review of Step 2 as far as it is missing (no block: the review; one block with `RETURN` and the Card not revised after it: the revision, then the second look; two blocks: done, open points are questions), then Step 3 |
| `CONFIRMED` | Create the worktrees that are missing (Step 3), then Step 4 |
| `IN-PROGRESS` | Step 4, at the point the next table gives |
| `READY-FOR-CHECK` | An `Accepted` line of the round below the last `Remarks at checkpoint 2` block: show the round's texts again, ask, then Step 7. Otherwise Step 6 |
| `IN-REVIEW` | Step 8, from its point 0 |
| `DONE` | Say so, with `Done:` and `PR:`, and stop |
| `BLOCKED: Q-NN` | The block rule below |

- Draft rule: note the commits in `Base read at:`, redo the Base and Notes points of Step 1. The planner revises only when the ticket changed, a file the Card cites changed since the noted commit (`git -C product/<repo> diff --name-only <noted commit>..HEAD`) or the developer asks; its brief names the reason, both commits and the changed files.
- Block rule: read the question's row (`grep -n -w "Q-NN" kb/open-questions.md kb/archive/*.md`). `answered` or `closed`: show the answer, set `Status:` back to the value of `Blocked from:`, empty that field, launch `docs-keeper`: "PROJ-NNN status <STATUS>", resume there (in `IN-PROGRESS` with a new coder round that gets the answer). An answer that changes the Card: as a changed ticket.
  Any other status: say what is waited for (the question, who it went to, since when), propose the next unblocked task, stop.

`IN-PROGRESS`, by the last `### Round N` blocks of the card (the first row that fits):

| The card shows | Continue with |
|---|---|
| No Implementation report | `coder`, Round 1 |
| A `Remarks at checkpoint 2` or `Review remarks` block in `## Approval` dated after the last report | `coder`, the next round, with those remarks |
| A report of Round N, a verdict of Round N that Step 4 asks for is missing | The missing one of `reviewer` and `tester`, Round N (both missing: both at once) |
| All verdicts of Round N are there, a `RETURN`, a `DEFECT` or notes among them, no report after it (notes on a round that only fixed notes do not count) | `coder`, Round N+1, with all the points; a third blocking round without a `Loop limit` line after it: Stop condition 1 |
| All verdicts of the last round are there and nothing is open | Step 5 (in `IN-REVIEW`: `publish.md` Step 8, point 8 or 9 by its point 0) |

This also holds in `IN-REVIEW` for a review round that has no `Published` line yet (`publish.md` Step 8, point 0). On a resume every brief says that an earlier run may have been cut off. The loop limit of Step 4 counts the rounds after the last remarks block or `Loop limit` line.

## Step 1: select

- `PROJ-NNN` given: take it. Not in the Tasks table: say so and go on only on the developer's word; right after the card is created, launch `docs-keeper`: "add PROJ-NNN to the plan" (a `todo` row from the snapshot).
- Free text given: `/task` needs a ticket. Draft one for the developer to create, in the team's shape (`kb/process.md` §Jira workflow), and stop.
- Nothing given: name the cards that are not `DONE` (`grep -n "^- Status:" kb/tasks/PROJ-*.md`), then apply the "Next task rule" of `kb/delivery-plan.md`.
- The ticket has a card: §Resuming a task. The points below are for a new card.
- The task waits for an unfinished ticket (`Depends on`) or an unanswered question in its `Needs` cell: say so and propose the best unblocked alternative. A question only in `Notes` does not block.
- Snapshot: run `jira-intake PROJ-NNN`. Create `kb/tasks/PROJ-NNN-<slug>.md` from `kb/tasks/_template.md` (slug: 2 to 4 lowercase words). Fill `Jira:`, the four Jira fields (`none` where Jira holds none), `Branch:`, `Created:`, and write the snapshot into `## Ticket`; a refresh replaces it whole. `Status:` stays `DRAFT`.
  `Branch:` follows `kb/repos/<repo>.md` §Conventions; where they give no pattern, `feature/PROJ-NNN-<kebab-description>`.
- Base, per repository the plan row and the ticket point to: `git -C product/<repo> fetch origin`, then `branch --show-current`, `status --porcelain` and `rev-list --count HEAD..origin/<base>`. A clone that is not clean or not on its base branch: list what is there and ask; never switch, stash, reset or commit on your own. Clean and behind: `git -C product/<repo> merge --ff-only origin/<base>`.
  Then write `Base read at:` (`<repo> <short commit> of origin/<base>, YYYY-MM-DD HH:MM`, entries joined by `; `; plus how far behind, where the fast-forward did not happen). Repeat before a planner run in a later session.
- Notes: where the clone's commit differs from the `Read at` row of `kb/repos/<repo>.md` §Facts, launch `docs-keeper` before the planner: "refresh repository notes <repo>, <old commit> to <new commit>, for PROJ-NNN: <the task's area in one line>".

## Step 2: draft

All briefs of this skill have a template in `.claude/skills/task/briefs.md`: read it once, before the first launch.

Launch `planner` with: the card path, the plan row, requirement IDs, decisions in force for the area, related questions and risks, the backlog rows that list the task, the repositories and their `Base read at:` commits. It fills the Card and its header fields.
If its `Repos:` names a repository that `Base read at:` lacks: do the Base point for it and, when that clone moved, let the planner re-check what it cited there.

`Risk: high`: launch `reviewer` with the brief "card review". `RETURN`: the points go to `planner` for one revision, and the reviewer looks at the changed points once more; what is still disputed then goes to the developer at Step 3 as a question. Other levels: no card review.

## Step 3: checkpoint 1 (the developer)

Show the planner's final message compactly: it is the digest in the order of this checkpoint (`.claude/agents/planner.md` §Final message). Read the Card yourself (`sh .claude/scripts/py.sh .claude/scripts/kb_section.py <card> Card`) only for a point the digest lacks.
Add: the key, Jira status, sprint, estimate and requirement IDs; the branch name and the worktree folder per repository; the risk level with its reason and what the card review changed; the coder's model when it is not the default; the path of the card. The developer may set another risk level (the planner writes it into the header); raised to `high`: first the card review of Step 2, then show what it changed.

A changed contract and a deviation from a rule of the team are never folded into "approach": each is shown on a line of its own, because the approval covers it. No line in the digest: say nothing, do not write "none".

Ask: approve, or correct. Then wait.
- Corrections: a short grill (3 to 5 questions per batch, each with your recommended answer) until the task is unambiguous. Brief `planner` to revise, show the changed points, repeat.
- Approved: per repository in `Repos:` the four points below, then `Status: CONFIRMED` and the Jira move that is due.

1. Base check: `git -C product/<repo> fetch origin`. If a file the Card cites is in `git -C product/<repo> diff --name-only <commit of Base read at>..origin/<base>`, ask: go on, or let the planner re-check first.
2. Worktree, unless `git -C product/<repo> worktree list` shows it: `git -C product/<repo> worktree add ../task-worktrees/<repo>-PROJ-NNN-<kebab-description> -b <branch> origin/<base>` (a branch that exists: `<branch>` in place of `-b <branch> origin/<base>`). Never `git switch` or `git checkout` in a clone.
3. Install: where `kb/repos/<repo>.md` §Commands names an install step for a new worktree, run it there.
4. Record: a `Worktree:` line per repository (`<repo> <worktree>`), `Confirmed:`, and in `## Approval`: the date; "approved as is" or the corrections and answers; per repository the base branch, the base commit (`git -C <worktree> rev-parse HEAD`) and the pre-existing changes (`git -C <worktree> status --porcelain` after the install step, or "none").

From here on, work without the developer except for the stop conditions.

## Step 4: implement, review, test

Set `Status: IN-PROGRESS` and launch `docs-keeper`: "PROJ-NNN in progress" (with the BL-NN rows the approved card moves or drops, and the card's open questions without a Q-NN).

Clock: with every launch of an agent, in the same message, `sh .claude/scripts/py.sh .claude/scripts/clock.py start "PROJ-NNN <agent> round <N>"`; `stop` with the same words when it is back. Checkpoint 2 names the total and the longest step (`clock.py show "PROJ-NNN"`).

1. `coder`, Round 1.
2. `Risk: normal` or `high`: `reviewer` and `tester` at the same time, in one message, on the same code. `Risk: small`: `reviewer` alone. Wait for every verdict before the next step, also when the first one is a `RETURN`.
3. Put the verdicts together:

| Verdicts of the round | Next |
|---|---|
| `RETURN` or `DEFECT` among them (a blocking round) | A new `coder` (never SendMessage to the old one), next round, with everything in one list: the points, the reproductions and the notes. Then again point 2, both on the delta |
| `CLEAN WITH NOTES`, nothing blocking | `coder`, next round, with the notes. Then only the `tester` on the delta (`small`: the `reviewer`); no second review |
| `CLEAN`, and `PASS` or `MANUAL` | Step 5. The manual checks are kept for Step 6 |

At most 2 blocking rounds; at the third the developer decides (Stop conditions). Notes of a round that itself only fixed notes go to `kb/backlog.md` as findings (Step 5), not into another round.
`Not checked` in a verdict names a criterion or an attack of the brief: send that agent back for it once. Still open: it is a check by hand in the Step 6 report, never silently a PASS.

A task that turns out to carry a sign of `high` (`.claude/rules/kb-conventions.md` §Risk and proof levels) moves up: let `planner` change `Risk:`, go on by the new level and say so at checkpoint 2.

Every brief names the worktree and the base commit per repository. An agent reads the sections its own file names; a brief adds one only when the round needs it (for example `In flight` when another open pull request touches the same file).

Coder model: `coder` runs on the model of its frontmatter. Launch it with `model: "opus"` when the card has `Risk: high`, or when the coder is sent back by a second blocking round in the task.
Then write `Model:` (`coder: opus from round N`), keep it for every later coder round and name the model in each coder brief.

## Stop conditions (ask the developer, then wait)

1. The loop limit is reached (a third blocking round). Write the answer into `## Approval` as `Loop limit, YYYY-MM-DD HH:MM: <one more round | accepted as it is: which points>`. The count starts again after this line; accepted points are not returned any more and stand in the Step 6 report.
2. Information only a person in the team has blocks the task. Launch `docs-keeper`: "PROJ-NNN blocked", with the question and who it goes to (it logs the Q-NN and sets the plan row). Write `Blocked from:` (the status now) and `Status: BLOCKED: Q-NN`, give the developer the question as a paste-ready message, propose the next unblocked task. The block is lifted only by §Resuming a task.
3. A choice would change scope, architecture or the security model beyond the card and the decisions in force.
4. A destructive or outward action is needed that this skill does not name (deleting data, deploying, anything on the team's systems, another git command that changes something).

Anything else: agents decide and record the assumption in their report; one a person must confirm becomes a question at Step 5. The developer sees both at checkpoint 2.

## Step 5: knowledge base

First the full checks, per worktree and on this very code: `sh .claude/scripts/py.sh .claude/scripts/checks.py status --dir <worktree>` shows a valid full receipt for every command §Commands names for the touched layers. Missing: run them once yourself through `checks.py run --kind full`. Red: compare with the baseline the coder's report names. The same failures as the baseline: go on and name them at Step 6. A new failure is a DEFECT: back to Step 4.

Launch `docs-keeper`: "task PROJ-NNN finished, update kb" (the Final report, proposed decisions, findings, questions, the plan row, the outgoing texts of round 1 in `outbox/PROJ-NNN/`; after a remarks round, the remarks, so that the report and the texts follow the new code). Then set `Status: READY-FOR-CHECK`.

## Step 6: checkpoint 2 (the developer)

First the ticket check. Then report in six parts:
1. Done: per acceptance criterion one line, with PASS or MANUAL.
2. Decisions: the new `proposed` decisions, one line each in words with the ID in brackets.
3. Checks: which tests and checks ran, with counts.
4. Check by hand: the exact steps of the manual checks and anything worth a look.
5. Findings and kb updates: backlog items, new questions, files changed.
6. Outgoing texts: every file of the round listed under `## Outgoing texts`, read from `outbox/PROJ-NNN/` now and shown word for word.

Ask: accept the result and these texts, or remarks.
- Remarks on the result: first write them into `## Approval` (`Remarks at checkpoint 2, YYYY-MM-DD HH:MM:`, one line per remark). A remark that changes or adds a criterion names its AC there, and you rewrite that criterion in the Card.
  Then set `Status: IN-PROGRESS` (the plan row stays `in-progress`). Then Step 4 from the `coder` with them at the card's risk level (no limit on remarks rounds; the verdicts as in Step 4), Step 5, and report again.
  A failure at publishing that needs a change of the code is such a round, with the failure as the remark.
- Remarks on a text: write the developer's wording into the file and show the file again.
- Accept: add the line `Accepted, YYYY-MM-DD HH:MM: <the files shown>` to `## Approval`, go to Step 7.

The accept covers the texts as shown in this session. After a later change of a file, or in a later session: show the texts again and ask before anything goes out.

## Steps 7 and 8: publish, then review and CI until the merge

Both are in `.claude/skills/task/publish.md`: read it whenever you reach Step 7 or Step 8 (after the accept, on `/task review PROJ-NNN`, or on a resume), and follow it.
- Step 7 commits, pushes and opens the pull request per repository from the accepted files (each command asks) and sets `IN-REVIEW`.
- Step 8 reads the pull requests, runs review remarks and red checks through coder, reviewer and tester, publishes the fix and the replies after the developer saw the texts, sets `DONE` when every pull request is merged and offers the cleanup of the worktree.

Claude never merges or approves a pull request and never resolves a review thread.
