# T-NNN: <task title>

<!-- One file per task: kb/tasks/T-NNN-<slug>.md. Created by planner at checkpoint 1.
     Section owners: planner (Card), orchestrator /task (Approval and the Status line), coder (Implementation report),
     reviewer (Review), tester (Test protocol), docs-keeper (Status, Final report). Never edit another role's section.
     Labels below are grepped: keep them character-exact. -->

- Status: DRAFT
- Week: Week <n>
- Estimate: E-NN | none
- Requirements: FR-NN, NFR-NN
- Depends on: T-NNN
- Decisions in force: D-NNN
- Created: YYYY-MM-DD
- Confirmed: 
- Done: 

Status values: `DRAFT` (planner wrote it) → `CONFIRMED` (developer approved at checkpoint 1) → `IN-PROGRESS` → `READY-FOR-CHECK` (checkpoint 2 report sent) → `DONE` (developer accepted). Also `BLOCKED: <reason>`.

## Card

### Goal
<One or two sentences: what is true when this task is done, in user terms.>

### In scope
- ...

### Out of scope
- <tempting adjacent work, named explicitly, with the task or backlog ID that owns it>

### Acceptance criteria
Every criterion names how it is verified. The tester runs exactly these.
- [ ] AC-1: ... | verified by: <command, test, scenario, expected result>
- [ ] AC-2: ... | verified by: ...

### Approach
<Planner's technical plan: modules, models, endpoints, components, libraries. What already exists in the code. Security notes.>

### Risks and assumptions
- Assumption: ... (source or reason)

### Open questions
- <question> | owner: developer | customer (Q-NN once logged)

## Approval
<!-- Orchestrator records checkpoint 1 here: date, "approved as is" or the corrections and grill answers,
     base commit (git rev-parse HEAD), pre-existing changes (git status --porcelain at approval, or "none"). -->

## Implementation report
<!-- coder: what changed per AC (files), commands run with results, assumptions taken, findings outside scope. Appended once per round: "Round 1", "Round 2". -->

## Review
<!-- reviewer: verdict CLEAN | RETURN, per round, with file:line evidence for every point. -->

## Test protocol
<!-- tester: per AC: command or scenario, actual result, PASS | FAIL. Verdict PASS | DEFECT | MANUAL, per round. -->

## Final report
<!-- docs-keeper: summary for checkpoint 2, decisions proposed (D-NNN), manual checks for the developer, kb files updated, backlog items added. The orchestrator reads it to report in chat. -->
