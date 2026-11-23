# Open questions to the customer

Purpose: everything we need from the customer, with status, so nothing is asked twice or forgotten.
Written by: `/process-meeting` (answers, sent confirmations), `/daily-prep` (marks questions as sent), docs-keeper (new questions from tasks). Last updated: 2026-11-23.

Status: `open` (not sent yet), `sent` (asked, waiting), `deferred` (asked; the customer cannot answer yet: ask again on `Send on`), `answered` (answer recorded and applied to every affected file), `closed` (settled without the customer's answer: who and why is in `Answer`).
Priority: `P0` blocks work this week; `P1` affects design or scope, needed within about a week; `P2` can wait, work goes on with a documented assumption.
`Send on`: always a date (YYYY-MM-DD), the planned day to ask or to ask again; `/daily-prep` picks up `open` and `deferred` rows whose date is today or earlier.
Cells hold the current state in at most two sentences plus the source. The history of a question lives in `kb/meetings/`; what was sent, word for word, in `kb/sent-messages.md`. No notes above the table.

## Questions

| ID | Question | Why it matters | To | Priority | Status | Send on | Sent | Answer | Answered | Affects |
|---|---|---|---|---|---|---|---|---|---|---|
