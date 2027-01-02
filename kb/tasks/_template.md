# PROJ-NNN: <ticket title as in Jira>

<!-- One file per task: kb/tasks/PROJ-NNN-<slug>.md. The task ID is the key of its Jira ticket. Created by the orchestrator (/task Step 1) from this template.
     One writer per header field. Orchestrator /task, alone: Status, Blocked from, Jira, Jira read, Jira updated, Sprint, Estimate, Base read at, Branch,
     Worktree, PR, Model, Created, Confirmed, Done. Planner: Risk, Repos, Requirements, Depends on, Decisions in force. Nobody else writes a header field.
     Section owners: orchestrator /task (Ticket, Approval, and in the Card only a criterion a remark changes or adds), planner (Card), coder (Implementation report), reviewer (Review), tester (Test protocol),
     docs-keeper (Final report, Outgoing texts). Never edit another role's section or field. Labels below are grepped: keep them character-exact. -->

- Status: DRAFT
- Blocked from: 
- Jira: PROJ-NNN, https://<Jira site of CLAUDE.md §Project>/browse/PROJ-NNN
- Jira read: YYYY-MM-DD HH:MM (when the Ticket section below was taken from Jira)
- Jira updated: <the ticket's `updated` value at that read, as Jira returned it>
- Risk: small | normal | high (<sign>)
- Repos: <short names from kb/repos/README.md, in the order their pull requests must merge>
- Base read at: none yet (then one entry per repository, joined by `; `: `<repo> <short commit> of origin/<base>, YYYY-MM-DD HH:MM`, the code the Card was planned against)
- Branch: <by the repository's convention; the same name in every repository of the task>
- Worktree: none yet (then one line per repository: `<repo> product/task-worktrees/<repo>-PROJ-NNN-<kebab-description>`; after the cleanup `<repo> removed YYYY-MM-DD`)
- PR: none yet (then every pull request of the card with its state, on one line, separated by commas: `<repo>#<number> <state>`; the state is `open`, `merged` or `closed`)
- Model: none yet (then a model that is not the agent's default, for example `coder: opus from round 2`)
- Sprint: <sprint of kb/delivery-plan.md §Sprints> | none
- Estimate: <Jira's Original estimate in hours> h | none
- Requirements: NFR-NN
- Depends on: PROJ-NNN
- Decisions in force: D-NNN
- Created: YYYY-MM-DD
- Confirmed: 
- Done: 

Status values: `DRAFT` (the card is being written) → `CONFIRMED` (approved at checkpoint 1; the worktrees exist) → `IN-PROGRESS` → `READY-FOR-CHECK` (the checkpoint 2 report is out) → `IN-REVIEW` (the developer accepted the result and the texts; every pull request of the card is opened, not all are merged) → `DONE` (every pull request of the card is merged).
Also `BLOCKED: Q-NN` (a person must answer first): `Blocked from:` then holds the status the card had, and is empty otherwise. Only the orchestrator changes the status; how a card is resumed from each status: the task skill, §Resuming a task.

## Ticket
<!-- orchestrator /task, through the jira-intake skill: the ticket as it stood at the `Jira read` time. Type, parent, sprint, labels, estimate;
     the description condensed; the acceptance criteria word for word; links; a digest of the comments; the sibling tickets under the same parent
     (key, title, status, assignee). A claim, not a specification. Replaced whole on a refresh, never edited by hand. -->

## Card

### Goal
<One or two sentences: what is true when this task is done, in user terms.>

### In scope
- ...
- Docs: <files to update when the change alters how the product is run, configured, called or used; leave the bullet out otherwise>

### Out of scope
- <tempting adjacent work, named explicitly, with the ticket or backlog ID that owns it>

### Acceptance criteria
At most 15; close cases are one criterion with a table of cases in its test. Every criterion names how it is verified and its proof level (`check:`, .claude/rules/kb-conventions.md §Risk and proof levels). Error and edge cases are criteria where the ticket, a constraint or a decision covers them. One the code must still handle without such a source ends in `(assumed)` and has its question under Open questions; any other is an Open question only.
- [ ] AC-1: ... | check: auto | verified by: <command, test, scenario or manual check, with the expected result>
- [ ] AC-2: ... (assumed) | check: run | verified by: ...

### Approach
<The technical plan per repository: modules and functions touched, config keys, tests to add, what already exists in the code (cited as <repo>:<path>:<line>).
The key technical choice with up to three options, the recommended one first, one line of trade-off each. For two repositories: the order in which their pull requests must merge. One commit per repository is the rule; more only when named here, with the files of each.>

### Contracts
<Only when the task changes what one repository or service sends and another reads (an endpoint, an event, a shared table, a config key); leave the section out otherwise.
Before: as it stands on the producer's base branch, cited. Works with the old other side: what happens between the two merges, or while the two deploys are apart.>

| From -> to | Before (`<repo>:<path>:<line>`) | After | Works with the old other side |
|---|---|---|---|
| <producer> -> <consumer> | <fields, types, codes> | <the same, changed parts only> | yes: <why> / no: <what makes it safe: the order, a second version, a switch> |

### Deviations from the team's rules
<Only when the approach breaks a written rule of the team; leave the section out otherwise. The best row is the one the simpler way makes unnecessary.>

| Rule (where it stands) | Why this task needs to break it | The simpler way that keeps it, and why it does not work here |
|---|---|---|

### Risks and assumptions
- Assumption: <a reversible choice made without asking> (reason)

### Open questions
- AC-2 (assumed): <question> | working assumption: <behaviour built> | owner: <person in the team>, P2
- <question> | owner: developer | <person in the team> (Q-NN once logged)

## Approval
<!-- orchestrator /task. Checkpoint 1: date, "approved as is" or the corrections and grill answers, and per repository the base branch, the base commit
     (git -C <worktree> rev-parse HEAD right after the worktree was created) and the pre-existing changes (git -C <worktree> status --porcelain, or "none").
     Later, each as a dated line or block written before the next agent is launched: a change of the ticket that a re-read found and the developer's answer;
     `Remarks at checkpoint 2, YYYY-MM-DD HH:MM:`; `Loop limit, YYYY-MM-DD HH:MM: <the decision>`; `Accepted, YYYY-MM-DD HH:MM: <the outgoing text files the developer saw>`, one per round;
     `Review remarks, YYYY-MM-DD HH:MM:` with, per remark, its comment ID, its kind and the choice; `Published, YYYY-MM-DD HH:MM: round N` once a review round is out;
     what the developer said about a publish. -->

## Implementation report
<!-- coder, one `### Round N, YYYY-MM-DD HH:MM` block per round: what changed per AC (files); commands run with results, for a new test the failing run before the passing one;
     `Docs: updated <files>` or `Docs: none needed, <reason>`; assumptions taken; findings outside scope. -->

## Review
<!-- reviewer: verdict CLEAN | CLEAN WITH NOTES | RETURN, per round, with <repo>:<file>:<line> evidence for every point;
     Risk high: first a block `### Card review: CLEAN | RETURN`. Risk small: with the proof per AC. -->

## Test protocol
<!-- tester: per AC: command or scenario, actual result, PASS | FAIL | MANUAL; the baseline used. Verdict PASS | DEFECT | MANUAL, per round. -->

## Final report
<!-- docs-keeper: summary for checkpoint 2, decisions proposed (D-NNN), choices made, manual checks for the developer, kb files updated, backlog items added. -->

## Outgoing texts
<!-- docs-keeper: the files in outbox/PROJ-NNN/ that hold what goes out, listed per round (`Round N:`; round 1 is the first publish, a review round takes the next number):
     <repo>-commit-r<round>.txt, <repo>-pr-title.txt, <repo>-pr-body.md, <repo>-reply-r<round>-<n>.md (each with the comment it answers), jira-comment.md.
     The developer sees every file word for word before it goes out; the orchestrator records that in Approval (`Accepted, ...`). -->
