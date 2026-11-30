# Process

Purpose: how the team works across repositories: how Jira is used and what each card status of this folder means there, how a change is released and deployed, what "done" asks. Branch, commit, pull request and CI facts of one repository: `kb/repos/README.md` and `kb/repos/<repo>.md` §Conventions, never here. Accounts and access: `kb/environments.md`.
Written by: docs-keeper, `/process-meeting`, `/checkup`. Last updated: YYYY-MM-DD.

## Jira workflow

Claude never writes to Jira. At each point below it names the move that is due and drafts the comment text; the developer makes the move.
The Jira status names in the table are those of a common workflow: replace them by the team's own, as the board shows them.

| Card status | Jira status that fits | When | The developer's move |
|---|---|---|---|
| `DRAFT` | To Do | The card is being written | none |
| `CONFIRMED`, `IN-PROGRESS` | In Progress | Checkpoint 1 passed | "To Do" to "In Progress" |
| `READY-FOR-CHECK` | In Progress | The checkpoint 2 report is out | none |
| `IN-REVIEW` | In Code Review | The developer accepted at checkpoint 2; every pull request of the card is opened (one per repository), not all merged. It stays through the review rounds of `/task review PROJ-NNN` | "In Progress" to "In Code Review" |
| `DONE` | the team's statuses after a merge, then Done | Every pull request of the card is merged | as the team does it (the table below) |
| `BLOCKED: Q-NN` | unchanged | A person must answer first | sends the question; a Jira comment if the developer wants one |

The board as the team runs it, and what the team expects after a merge:

| Board column | Statuses mapped to it | Who moves a ticket there, and when | Source |
|---|---|---|---|

<!-- The shape of a ticket in this team (summary prefix, description sections, how acceptance criteria are written), with a source: `/task` drafts a new ticket in this shape. -->

## Releases and deploys

Agents never deploy. The table exists so that a card's manual checks name the right path.

| Step | Who | How | Source |
|---|---|---|---|

## Definition of done and review

| Gate | What it asks | Source |
|---|---|---|

## Not verified

<!-- What this file claims without a source or a check. -->
