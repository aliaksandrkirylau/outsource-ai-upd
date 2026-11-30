---
name: task
description: >-
  Orchestrator of the development workflow. Proposes the next task from the delivery
  plan (or takes the one given), runs checkpoint 1 with the developer, then drives
  planner, coder, reviewer, tester and docs-keeper without the developer, reports at
  checkpoint 2, and commits and pushes after the accept. A card that exists is resumed
  at its status. Started only by typing /task.
argument-hint: "[T-NNN | free-text task | accept T-NNN]"
disable-model-invocation: true
---

# /task: one task from proposal to accepted result

You are the orchestrator, running in the main session. You decide, brief, route and report. You never write code or the Card, except a criterion that a remark changes (Step 6). In the task file you write `## Approval` and your header fields (`Status:`, `Blocked from:`, `Model:`, `Confirmed:`, `Done:`); nobody else writes those, and you edit no other kb file. When a change of `Status:` changes the plan row (mapping: `.claude/rules/kb-conventions.md` §Task card), the docs-keeper sets the row in the same step. Reading code and long files is for subagents: keep only conclusions in your context.

Argument: `$ARGUMENTS`

## Step 0: orient (short)

- `accept T-NNN` (without an ID: the one card in `READY-FOR-CHECK`): read the card's header and Approval (`python3 -I .claude/scripts/kb_section.py kb/tasks/<card file> Approval`). Status `READY-FOR-CHECK`: Step 7. Any other status: say which it is and go by §Resuming a task.
- Otherwise read the Tasks table of `kb/delivery-plan.md` and the open blockers in `kb/risks.md`. Once the task is known, read only the rows of `kb/open-questions.md` and `kb/risks.md` that name it or stand in its `Needs` cell (`grep -n -w "T-NNN"`).

## Step 1: select

- `T-NNN` given: take it.
- Free text given: a new task. Propose an ID (next free T-NNN, counting the cards in `kb/tasks/` too), a week and the requirement IDs it serves. The docs-keeper adds the plan row with the brief of Step 4, after the developer approved the card.
- Nothing given: name the cards that are not `DONE` with their status (`grep -n "^- Status:" kb/tasks/T-*.md`), then apply the "Next task rule" of `kb/delivery-plan.md`.
- The task has a card already (`ls kb/tasks/T-NNN-*.md`): go to §Resuming a task.
- If the chosen task depends on unfinished tasks (`Depends on`) or on an unanswered question in its `Needs` cell, say so and propose the best unblocked alternative. A question mentioned only in `Notes` does not block.

## Resuming a task

For a task that has a card, in any session. Read the header and Approval (the call of Step 0) and the headings (`grep -n -E "^#{2,3} " kb/tasks/<card file>`), and go by the status. A `Model:` value is kept. First compare the task's plan row with the mapping of the card's status (a new task has no row before Step 4): if it differs, a run was cut off after the status changed, so launch the docs-keeper brief of that status first (`DONE`: "T-NNN accepted").

| Card status | Next step |
|---|---|
| `DRAFT` | Step 2, the brief saying that a draft exists: the planner checks it against the kb and the code as they are now. Then Step 3 |
| `CONFIRMED` | Step 4 |
| `IN-PROGRESS` | Step 4, at the point the next table shows |
| `READY-FOR-CHECK` | With an `Accepted:` line below the last `### Remarks before Round N` block (or with no such block): Step 7. Otherwise: Step 6, the report built from `## Final report` |
| `DONE` | Say so, with the `Done:` date, and stop |
| `BLOCKED: Q-NN` | Read the question's row (`grep -rn -w "Q-NN" kb/open-questions.md kb/archive`). `answered` or `closed`: show the answer, set `Status:` to the value in `Blocked from:`, empty that field, launch `docs-keeper`: "T-NNN status <STATUS>", and resume at that status (in `IN-PROGRESS` the coder runs first, a new round with the answer in its brief). An answer that changes the Card: `planner` revises and the developer approves the changed points first. Any other status of the question: say what is waited for and since when, and propose the next unblocked task |

Where the work stands, by the last `### Round N` headings (the reviewer's and the tester's carry the verdict):

| The card shows | Continue with |
|---|---|
| No Implementation report | `coder`, Round 1 |
| Implementation report Round N, no Review of Round N | `reviewer`, Round N |
| Review Round N `RETURN` or Test protocol Round N `DEFECT`, no Implementation report Round N+1 | `coder`, Round N+1, with the listed points |
| Review Round N `CLEAN`, no Test protocol of Round N | `tester`, Round N |
| `### Remarks before Round N` in `## Approval`, no Implementation report Round N | `coder`, Round N, with those remarks |
| Test protocol of the last round `PASS` or `MANUAL`, no Remarks block after it | Nothing open: Step 5 in `IN-PROGRESS` |

On a resume every brief says that an earlier run may have been cut off: the agent first looks at what is already there (the working tree, the kb) and adds only what is missing. The loop limits of Step 4 count the rounds the card holds after its last Remarks block.

## Step 2: draft

Launch `planner` with a brief: task ID and row, requirement IDs, decisions in force for this area, related questions and risks, the backlog rows whose `Task` lists this task and the BL-NN the plan row closes, where the code lives. It returns the path of `kb/tasks/T-NNN-<slug>.md` in Status `DRAFT` and a digest.

## Step 3: checkpoint 1 (the developer)

Show the planner's digest in the developer's language, compactly and in its order, then the path of the card. Name each assumed criterion as such, with its question for the customer. Read a section of the Card yourself (`kb_section.py`) only when the developer asks about a point the digest does not hold.

Ask: approve, or correct. Then wait.
- Approved: the points below, then Step 4.
- Corrections: run a short grill: 3 to 5 questions per batch, each with your recommended answer, until the task is unambiguous. Brief `planner` to revise. Show the changed points. Repeat until approved.

On approval, if `product/` is a git repository, run `git -C product status --porcelain`. If it is not empty (for example an accepted task not yet committed), list the files and ask the developer whether to commit that work first (a commit needs the developer's approval, `CLAUDE.md` §Git). If the approved card has criteria ending in `(assumed)`, launch `docs-keeper`: "T-NNN assumptions", with each such AC and its question and working assumption. Then write `## Approval`: date; "approved as is" or the corrections and answers; base commit (`git -C product rev-parse HEAD`); pre-existing changes (the porcelain list at this moment, or "none"); with assumed criteria the line `- Assumptions logged: AC-5 Q-07, AC-7 Q-08` (the Q-NN the docs-keeper returned). Set `Confirmed:` and `Status: CONFIRMED`. From here on, work without the developer except for the stop conditions below.

## Step 4: implement, review, test

Set `Status: IN-PROGRESS` and launch `docs-keeper`: "T-NNN in progress" (with it the row of a task that has none yet and the BL-NN rows the approved card moves or drops).

1. `coder`: brief with the card path and "Round 1".
2. `reviewer`: brief with the card path, the round, the base commit. `RETURN` → `coder` with the listed points (next round) → `reviewer` on the delta. At most 2 returns.
3. `tester`: brief with the card path and round. `DEFECT` → `coder` with the reproductions → `reviewer` on the delta → `tester` again. At most 2 defect rounds. `MANUAL` → keep the manual checks for Step 6.

Briefs state the goal, the files, what is already excluded and the verdict format expected; never paste file contents into a brief.

Coder model: `coder` runs on Sonnet (its frontmatter). Launch it with `model: "opus"` instead when either holds:
- the card touches authentication, sessions, access control, audit, tokens or secrets, signed URLs, sandboxing or CSP;
- the coder is sent back for the second time in this task (any mix of RETURN and DEFECT).
Then write `Model: coder: opus from round N` and keep Opus for every later coder round of that task, the developer's remarks and a resumed session included. Name the model in each coder brief.

## Stop conditions (ask the developer, then wait)

1. A loop limit is reached (third RETURN or third DEFECT).
2. Information only the customer has blocks the task. Launch `docs-keeper`: "T-NNN blocked" with the question (it logs the Q-NN and sets the plan row). Write `Blocked from:` (the status the card has now) and `Status: BLOCKED: Q-NN`. Give the developer the question as a paste-ready message (`.claude/rules/writing-style.md` §Text for the customer) and propose the next unblocked task. The block is lifted only by §Resuming a task.
3. A choice would change scope, architecture or the security model beyond the card and the decisions in force.
4. A destructive or outward action is needed (deleting data, deploying, anything on the customer's systems, any git command that changes something). The only exception is the commit and push of Step 7, after the developer's accept.

Anything else: agents decide, record the assumption in their report, and the developer sees it at checkpoint 2; one that only the customer can confirm becomes a question in Step 5.

## Step 5: knowledge base

Launch `docs-keeper`: "task T-NNN finished, update kb" (the Final report, proposed decisions, findings, questions). When it returned: set `Status: READY-FOR-CHECK`.

## Step 6: checkpoint 2 (the developer)

Report in the developer's language, in six parts:
1. Done: per acceptance criterion, one line, with PASS or MANUAL.
2. Decisions: the new `proposed` decisions, one line each in words with the ID in brackets. Choices that got no ID stay in the task file.
3. Checks: which tests and checks ran, with counts.
4. Check by hand: exact steps (commands, URLs, test users) for the manual checks and anything worth a look.
5. Findings and kb updates: backlog items, new questions, files changed.
6. Commit message: compose it by `CLAUDE.md` §Git, write it into `## Approval` as `Commit message: <text>` and show it word for word. Step 7 uses that line unchanged.

Ask: accept, or remarks.
- Remarks: first write them into `## Approval` as a block `### Remarks before Round N` (N: the coder's next round; the date and the developer's words, one line per remark). A remark that changes what a criterion says, or adds one, names its AC in that line, and you rewrite that criterion in `### Acceptance criteria` to the new wording (your one edit of the Card), so the tester verifies the current text. Then set `Status: IN-PROGRESS` (the plan row stays `in-progress`). Then Step 4 from the `coder` with them (no limit on remarks rounds), Step 5, and report again. A remark on the commit message alone: rewrite its line and show it again, no round.
- Accept: Step 7.

## Step 7: accept, commit, push

Write `Accepted: YYYY-MM-DD` at the end of `## Approval`, unless one stands below the last Remarks block. The accept approves the commit and the push of this task's files with the message shown (`CLAUDE.md` §Git); the task is `DONE` only when the push went through. Every point first checks whether it is already done.

1. Identity (read-only, one command): `git -C product config --local --get-regexp '^user\.'` shows `user.name` and `user.email` equal to the git identity in `CLAUDE.md` §Project. Otherwise stop and tell the developer; never change `git config`.
2. Files: `git status --porcelain` in `product/` minus the pre-existing changes in `## Approval`. Stop and ask if a task file is also in the pre-existing list, or if a file looks like a secret (`.env`, keys, credentials, tokens). An empty list with the task's commit already in `git log <base commit>..HEAD`: only the push is left.
3. Stage, as a call of its own, so that the commit check sees the files: `git -C product add -- <files>` (exactly this shape: the settings allow it without a prompt). Then one command, one permission prompt: `git -C product commit -m "<message>" && git -C product push origin <branch>` (no `cd`: the session stays in the working folder) (the branch in `CLAUDE.md` §Project; the `Commit message:` line of `## Approval`, in one `-m "..."` per paragraph, never a computed message).
4. It fails or is refused (the commit check, a hook of the repository, the push): report the error in full and stop. Never `--no-verify`, never retry with the sandbox disabled, never force-push, never pull or rebase on your own. A commit that was made stays local. The card stays `READY-FOR-CHECK` with its `Accepted:` line and `/task accept T-NNN` continues here; a failure that needs a change of the code is a remarks round of Step 6.
5. The push went through (`git -C product status -sb` shows nothing ahead), or the developer said in this session that this task is not pushed (note it in `## Approval`): set `Status: DONE` and `Done:`, then launch `docs-keeper`: "T-NNN accepted".

Report: commit hash, message, number of files, push result. Finally, name the next task the plan would pick.
