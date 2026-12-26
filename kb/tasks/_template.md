# T-NNN: <task title>

<!-- One file per task: kb/tasks/T-NNN-<slug>.md, created by the planner at checkpoint 1.
     One writer per header field and per section: .claude/rules/kb-conventions.md §Task card. Never edit another role's part.
     Labels below are grepped: keep them character-exact. -->

- Status: DRAFT
- Blocked from: 
- Model: 
- Risk: small | normal | high (<sign>)
- Week: Week <n>
- Estimate: E-NN | none
- Requirements: FR-NN, NFR-NN
- Depends on: T-NNN
- Decisions in force: D-NNN
- Created: YYYY-MM-DD
- Confirmed: 
- Done: 

Status: `DRAFT` → `CONFIRMED` → `IN-PROGRESS` → `READY-FOR-CHECK` → `DONE` (remarks at checkpoint 2 send it back to `IN-PROGRESS`); also `BLOCKED: Q-NN`, with the status the card had in `Blocked from:`. `Model:` holds a coder model that is not the default (`coder: opus from round 2`).

## Card

### Goal
<One or two sentences: what is true when this task is done, in user terms.>

### In scope
- ...

### Out of scope
- <tempting adjacent work, named explicitly, with the task or backlog ID that owns it>

### Acceptance criteria
At most 15; close cases are one criterion with a table of cases in its test. Every criterion names how it is verified, in three lines at most, and its proof level (`check:`, .claude/rules/kb-conventions.md §Risk and proof levels). A criterion no source covers ends in `(assumed)` and has its question under Open questions.
- [ ] AC-1: ... | check: auto | verified by: <command, test, scenario, expected result>
- [ ] AC-2: ... (assumed) | check: run | verified by: ...

### Approach
<Planner's technical plan: modules, models, endpoints, components. What already exists in the code. Security notes.
For the one key technical choice: up to three options, the recommended first, one line of trade-off each.>

### Risks and assumptions
- Assumption: <a reversible choice made without asking> (reason)

### Open questions
- AC-2 (assumed): <question> | working assumption: <behaviour built> | owner: customer, P2
- <question> | owner: developer | customer

## Approval
<!-- orchestrator: checkpoint 1 (date, "approved as is" or the corrections and grill answers, base commit, pre-existing changes or "none",
     with assumed criteria `- Assumptions logged: AC-2 Q-NN`).
     Later: `Loop limit, YYYY-MM-DD HH:MM: <the decision>`; `### Remarks before Round N` (date, the developer's remarks, written before the coder runs; a remark that changes a criterion
     names its AC and the orchestrator rewrites that criterion), the line `Commit message: <text>`
     shown at checkpoint 2, and at the end the line `Accepted: YYYY-MM-DD`. -->

## Implementation report
<!-- coder, one `### Round N` block per round: what changed per AC (files), commands with results and the baseline, assumptions, findings outside scope, the Docs line. -->

## Review
<!-- reviewer, one `### Round N: CLEAN | CLEAN WITH NOTES | RETURN` block per round, with file:line evidence for every point;
     Risk high: first a block `### Card review: CLEAN | RETURN`. Risk small: with the proof per AC. -->

## Test protocol
<!-- tester, one `### Round N: PASS | DEFECT | MANUAL` block per round: per AC the command or scenario, the actual result, PASS | FAIL | MANUAL; the baseline used. -->

## Final report
<!-- docs-keeper: summary for checkpoint 2, decisions proposed (D-NNN), manual checks for the developer, kb files updated, backlog items added. -->
