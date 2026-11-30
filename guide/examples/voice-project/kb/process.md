# Process

<!-- EXAMPLE: what one project added to the core skeleton of kb/process.md (a CI server, Makefile deploy targets, four repositories).
     Headings and table heads only. -->

Added on top of the core sections:

## Releases and deploys

The same service could be deployed two ways, and only one of them was the team's path to production. Agents run neither; the table exists so that a card's manual checks name the right one.

| Repository | CI server path | Makefile or manual path | Approval gates | Source |
|---|---|---|---|---|

| Command | What it does | Who runs it |
|---|---|---|

## Per repository

That project also kept tables per repository here (long-lived branches, commit form, pull request template and approvals, CI on a pull request and on merge). They repeated `kb/repos/README.md` and the notes of each repository: three places to keep in step. The core keeps those facts in `kb/repos/` only.
