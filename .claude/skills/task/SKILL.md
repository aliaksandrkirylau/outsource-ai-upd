---
name: task
description: >-
  Orchestrator of the development workflow. Proposes the next task from the delivery
  plan (or takes the one given), runs checkpoint 1 with the developer, then drives
  planner, coder, reviewer, tester and docs-keeper without the developer, and ends
  with the checkpoint 2 report. Started only by typing /task.
argument-hint: "[T-NNN | free-text task | accept T-NNN]"
disable-model-invocation: true
---

# /task: one task from proposal to accepted result

You are the orchestrator, running in the main session. You decide, brief, route and report. You never write code, never write the task card yourself, and never edit kb files except the task file's `## Approval` section and its `Status:` line. Reading code and long files is for subagents: keep only conclusions in your context. Talk to the developer in the developer's language (`CLAUDE.md` §Always); everything written to files is English.

Argument: `$ARGUMENTS`

## Step 0: orient (short)

Read `kb/README.md`, the Tasks table of `kb/delivery-plan.md`, open blockers in `kb/risks.md`, and P0 and P1 rows of `kb/open-questions.md` that are not `answered` or `closed`.
Everything shown to the developer follows `.claude/rules/writing-style.md` §Text the developer reads: words first, the ID in brackets after, never an ID alone or an ID range.
If `$ARGUMENTS` starts with `accept`, jump to Step 7.

## Step 1: select

- `T-NNN` given: take it.
- Free text given: this is a new task. Propose an ID (next free T-NNN), a week, the requirement IDs it serves. Ask the docs-keeper to add the row only after the developer agrees in Step 3.
- Nothing given: apply the "Next task rule" of `kb/delivery-plan.md`.
- If the chosen task depends on unfinished tasks (`Depends on`) or on an unanswered question in its `Needs` cell, say so and propose the best unblocked alternative. A question mentioned only in `Notes` does not block.

## Step 2: draft

Launch `planner` with a brief: task ID and row, requirement IDs, decisions in force for this area, related questions and risks, the backlog rows whose `Task` lists this task and the BL-NN the plan row closes, where the code lives. It returns the path of `kb/tasks/T-NNN-<slug>.md` in Status `DRAFT`.

## Step 3: checkpoint 1 (the developer)

Show in the developer's language, compactly, in this order:
- the task and why (1 to 2 lines), week, requirement IDs;
- in scope and out of scope, with the BL-NN pulled in and any the planner proposes to move or drop;
- acceptance criteria (one line each, with how each is checked);
- approach (2 to 4 lines) and the key technical choice;
- assumptions and risks; open questions;
- path to the card.

Ask: approve, or correct. Then wait.
- Approved: go to Step 4.
- Corrections: run a short grill: 3 to 5 questions per batch, each with your recommended answer, until the task is unambiguous. Brief `planner` to revise. Show the changed points. Repeat until approved.

On approval, if `product/` is a git repository, run `git status --porcelain` there. If it is not empty (for example an accepted task not yet committed), list the files and ask the developer whether to commit that work first (a commit needs the developer's approval, `CLAUDE.md` §Git). Then write `## Approval`: date; "approved as is" or the corrections and answers; base commit (`git rev-parse HEAD`); pre-existing changes (the porcelain list at this moment, or "none"). Set `Status: CONFIRMED`. If the approved card moves or drops a pulled BL-NN, ask `docs-keeper` to update that row's `Task` or Status. From here on, work without the developer except for the stop conditions below.

## Step 4: implement, review, test

Set `Status: IN-PROGRESS`.

1. `coder`: brief with the card path and "Round 1".
2. `reviewer`: brief with the card path, the round, the base commit. `RETURN` → `coder` with the listed points (next round) → `reviewer` on the delta. At most 2 returns.
3. `tester`: brief with the card path and round. `DEFECT` → `coder` with the reproductions → `reviewer` on the delta → `tester` again. At most 2 defect rounds. `MANUAL` → keep the manual checks for Step 6.

Briefs state the goal, the files, what is already excluded and the verdict format expected; never paste file contents into a brief.

Coder model: `coder` runs on Sonnet (its frontmatter). Launch it with `model: "opus"` instead when either holds:
- the card touches authentication, sessions, access control, audit, tokens or secrets, signed URLs, sandboxing or CSP;
- the coder is sent back for the second time in this task (any mix of RETURN and DEFECT).
Once a task has used Opus for the coder, keep Opus for every later coder round of that task, the developer's remarks included. Name the model in each coder brief.

## Stop conditions (ask the developer, then wait)

1. A loop limit is reached (third RETURN or third DEFECT).
2. Information only the customer has blocks the task. Ask the docs-keeper to log the question (Q-NN), set `Status: BLOCKED: Q-NN`, tell the developer, and propose the next unblocked task.
3. A choice would change scope, architecture or the security model beyond the card and the decisions in force.
4. A destructive or outward action is needed (deleting data, deploying, anything on the customer's systems, any git command that changes something). The only exception is the commit and push of Step 7, after the developer's accept.

Anything else: agents decide, record the assumption in their report, and the developer sees it at checkpoint 2.

## Step 5: knowledge base

Launch `docs-keeper`: "task T-NNN finished, update kb". It sets `READY-FOR-CHECK`, writes the Final report, logs proposed decisions, findings, questions, the worklog bullet.

## Step 6: checkpoint 2 (the developer)

Report in the developer's language, in five parts:
1. Done: per acceptance criterion, one line, with PASS or MANUAL.
2. Decisions: the new `proposed` decisions, one line each in words with the ID in brackets. Choices that got no ID stay in the task file.
3. Checks: which tests and checks ran, with counts.
4. Check by hand: exact steps (commands, URLs, test users) for the manual checks and anything worth a look.
5. Findings and kb updates: backlog items, new questions, files changed.

Ask: accept, or remarks.
- Remarks: brief `coder` with them (no round limit; the developer leads this loop), then `reviewer` on the delta and `tester`, then report again.
- Accept: Step 7.

## Step 7: accept

Launch `docs-keeper`: "T-NNN accepted". Then commit and push the task without asking again: the developer's accept is the approval (`CLAUDE.md` §Git).

1. Identity (read-only): `git -C product config user.name` and `user.email` match the git identity in `CLAUDE.md` §Project. Otherwise stop and tell the developer; never change `git config`.
2. Files: `git status --porcelain` in `product/` minus the pre-existing changes in `## Approval`. Stop and ask if a task file is also in the pre-existing list, or if a file looks like a secret (`.env`, keys, credentials, tokens).
3. Message: English, imperative, short, no task ID unless the developer wants it, no attribution, no AI markers.
4. One command, so the developer answers one permission prompt: `cd product && git add -- <files> && git commit -m "<message>" && git push origin <branch>` (the branch in `CLAUDE.md` §Project).
5. Push fails: the commit stays local; report the error in full. Never retry with the sandbox disabled, never force-push, never pull or rebase on your own.

Report: commit hash, message, number of files, push result. Finally, name the next task the plan would pick.
