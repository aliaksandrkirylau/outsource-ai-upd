# PROJ-NNN: <ticket title as in Jira>

<!-- One file per task: kb/tasks/PROJ-NNN-<slug>.md. The task ID is the key of its Jira ticket. Created by the orchestrator (/task Step 1) from this template.
     One writer per header field. Orchestrator /task, alone: Status, Blocked from, Jira, Jira read, Jira updated, Sprint, Estimate, Base read at, Branch,
     Worktree, PR, Model, Created, Confirmed, Done. Planner: Repos, Requirements, Depends on, Decisions in force. Nobody else writes a header field.
     Section owners: orchestrator /task (Ticket, Approval, the `Approved:` lines under Outgoing texts), planner (Card), coder (Implementation report),
     reviewer (Review), tester (Test protocol), docs-keeper (Final report, the file list under Outgoing texts). Never edit another role's section or field.
     Labels below are grepped: keep them character-exact. -->

- Status: DRAFT
- Blocked from: 
- Jira: PROJ-NNN, https://acme.atlassian.net/browse/PROJ-NNN
- Jira read: YYYY-MM-DD HH:MM (when the Ticket section below was taken from Jira)
- Jira updated: <the ticket's `updated` value at that read, as Jira returned it>
- Repos: <short names from kb/repos/README.md, in the order their pull requests must merge>
- Base read at: none yet (then one entry per repository, separated by `; `: `<repo short name> <short commit> of origin/<base>, YYYY-MM-DD HH:MM`, the code the Card was planned against)
- Branch: `feature/PROJ-NNN-<kebab-description>` (the same name in every repository of the task)
- Worktree: none yet (then one line per repository: `<repo short name> product/task-worktrees/<repo short name>-PROJ-NNN-<kebab-description>`)
- PR: none yet (then every pull request of the card with its state, on one line: `<repo short name>#<number> open | merged | closed`, separated by commas)
- Model: none yet (then a model that is not the agent's default, for example `coder: opus from round 2`)
- Sprint: <sprint number of kb/delivery-plan.md §Sprints> | none
- Estimate: <Jira's Original estimate in hours> h | none
- Requirements: NFR-NN
- Depends on: PROJ-NNN
- Decisions in force: D-NNN
- Created: YYYY-MM-DD
- Confirmed: 
- Done: 

Status values: `DRAFT` (the card is being written) → `CONFIRMED` (developer approved at checkpoint 1; the worktrees exist) → `IN-PROGRESS` → `READY-FOR-CHECK` (checkpoint 2 report sent) → `IN-REVIEW` (developer accepted the result and approved the texts; the pull requests are open and marked ready after their draft round) → `DONE` (every pull request of the card merged). Also `BLOCKED: Q-NN` (a person must answer first): `Blocked from:` then holds the status the card had, and is empty otherwise. Only the orchestrator changes the status; how a card is resumed from each status: the task skill, §Resuming a task.

## Ticket
<!-- orchestrator /task, through the jira-intake skill: the ticket as it stood at the `Jira read` time. Type, parent, sprint, labels, estimate;
     the description condensed; the acceptance criteria word for word; links; a digest of the comments; the sibling tickets under the same parent
     (key, title, status, assignee). A claim, not a specification. Replaced whole on a refresh, never edited by hand. -->

## Card

### Goal
<One or two sentences: what is true when this task is done, in user terms.>

### In scope
- ...

### Out of scope
- <tempting adjacent work, named explicitly, with the ticket or backlog ID that owns it>

### Acceptance criteria
Every criterion names how it is verified. The tester runs exactly these.
- [ ] AC-1: ... | verified by: <command, test, scenario, expected result>
- [ ] AC-2: ... | verified by: ...

### Approach
<Planner's technical plan per repository: modules and functions touched, config keys, tests to add, what already exists in the code (cited as <repo>:<path>:<line>). For two repositories: the order in which their pull requests must merge. One commit per repository is the rule; more than one only when named here, with the files of each.>

### Team plan file
<Where the repository expects a plan with the change (`kb/repos/<name>.md` §Conventions): the path `docs/plans/PROJ-NNN_<slug>.md` and its text in the team's shape (Problem, Solution, decisions, checkbox Tasks, Notes), written in the team's words with nothing of this knowledge base in it. Otherwise: `none: <reason>`.>

### Risks and assumptions
- Assumption: ... (source or reason)

### Open questions
- <question> | owner: developer | <person in the team> (Q-NN once logged)

## Approval
<!-- orchestrator /task records checkpoint 1 here: date, "approved as is" or the corrections and grill answers,
     and per repository: base branch, base commit (git -C <worktree> rev-parse HEAD right after the worktree was created),
     pre-existing changes (git -C <worktree> status --porcelain after the install step, or "none").
     Later: one dated line per change of the ticket that a re-read found (what changed, the developer's answer);
     one dated block per round of the developer's remarks (`Remarks at checkpoint 2, YYYY-MM-DD HH:MM:`) and of review remarks
     (`Review remarks, YYYY-MM-DD HH:MM:`, per remark its comment ID, its kind and the choice), written before the coder is launched. -->

## Implementation report
<!-- coder: what changed per AC (files), commands run with results, assumptions taken, findings outside scope. Appended once per round: "Round 1", "Round 2". -->

## Review
<!-- reviewer: verdict CLEAN | RETURN, per round, with file:line evidence for every point. -->

## Test protocol
<!-- tester: per AC: command or scenario, actual result, PASS | FAIL. Verdict PASS | DEFECT | MANUAL, per round. -->

## Final report
<!-- docs-keeper: summary for checkpoint 2, decisions proposed (D-NNN), manual checks for the developer, kb files updated, backlog items added. The orchestrator reads it to report in chat. -->

## Outgoing texts
<!-- docs-keeper: the files in outbox/PROJ-NNN/ that hold what goes out, listed per round (round 1 is the first publish; a review round takes the next number):
     <repo short name>-commit-r<round>.txt, <repo short name>-pr-title.txt, <repo short name>-pr-body.md,
     <repo short name>-reply-r<round>-<n>.md (each with the comment it answers), jira-comment.md.
     orchestrator: one line per round, `Approved: YYYY-MM-DD HH:MM, <file> sha256 <first 12 hex characters>, ...` (shasum -a 256 <file>), written only after the
     developer approved the exact texts in the session that publishes. The guard refuses a commit, a pull request or a comment whose text file from
     outbox/PROJ-NNN/ has no fingerprint in such a line: a text changed after the approval is shown and approved again. -->
