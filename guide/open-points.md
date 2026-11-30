# Open points of the setup

What two independent audits and one live test run (2026-11-23 and 2026-11-24) found and what was left on purpose when the setup was closed for real work. Nothing here stops a task. Each point is taken up through `/claude-setup`, one at a time, when it starts to hurt. History of what was fixed: `.claude/CHANGELOG.md`.

## Limits that no setting here removes

| Limit | What it means for you |
|---|---|
| A test run and a `make` target run the code they are given, with this machine's rights | An instruction planted in a ticket, a page or a review remark could have an agent write a test or a Makefile and run it. The guard and the Auto mode read text; they do not sandbox. This machine holds admin AWS profiles and a GitHub token that can write. Keep no admin AWS session signed in while agents work, and prefer a read-only profile for daily use |
| The folder's history is local only | Since 2026-11-24 the folder is a local git repository: `git diff` shows what a session changed, `git restore <file>` brings a file back, `/worklog` commits at the end of the day. It lives on the same disk and is never published, so it does not replace a backup of the machine. Between two commits a wrong overwrite is still only as recoverable as the last commit |
| The guard reads commands, not programs | A script in Node, Perl or Ruby, a Python file of a clone outside its script folders and a container with a mounted home folder are not opened. They are not on the allow list, so a prompt or the Auto mode's classifier still stands in front of them |
| The approval fingerprint covers text files in `outbox/` | The real gate before anything leaves is the permission prompt, which shows the text. Read it before you allow |
| The guard is one file for every Claude session on this machine | If a session says the guard failed, restore it in a terminal: `cp {{WORKING_FOLDER}}/local/guard.last-good.py {{WORKING_FOLDER}}/.claude/hooks/guard.py` |

## Not run live yet

The test run went from `/task` to checkpoint 1. The build (coder, reviewer, tester), the checkpoint 2 report, the fingerprint check at publishing, a review round and a card with two repositories have been walked through on paper only. The first real ticket is their first run: expect to stop once or twice and tell `/claude-setup` what happened.

## Left for later

| Area | Point |
|---|---|
| Cost | Every status change of a task launches the docs-keeper for one cell: five to nine short agent runs per ticket |
| Cost | A task card is large (38 KB for a 12 h ticket) and every agent reads its Card section every round; the section helper cannot cut below a `##` heading |
| Cost | `CLAUDE.md` is long (about 18 KB) and loads into every session and every agent |
| Pipeline | Nothing looks at CI or review after a pull request is opened until you type `/task review PROJ-NNN`; `/daily-prep` lists your open pull requests with their checks |
| Pipeline | The plan's `Needs` cell does not hold every blocker the risks table names: the example ticket (PROJ-123) leans on four open questions that stand only in its notes, so `/task` does not stop on them |
| Pipeline | Nothing but your reading at checkpoint 1 compares the card with the ticket's own criteria |
| Pipeline | A ticket dropped in Jira has no card status; after a squash merge git refuses to delete the task branch without force |
| Routine | Hours logged in a sprint cannot be summed the way the skills are told to read the worklog; the worklog is append-only by rule and `/worklog` rewrites the day's file |
| Routine | Three mechanisms have no writer: the `held` mark of a sprint review, the closing date the archive needs, the way a watched ticket leaves its table. A Confluence page that changed is flagged and never re-read by itself |
| Routine | The Jira intake has no rule for "Jira cannot be reached" and "nothing differs" |
| Knowledge base | Facts about people and process cite "the developer" or "this machine" instead of a dated source; about twenty roles in the people table are marked as guesses |
| Knowledge base | Jira state is repeated in the overview and the process file and goes stale there; the plan is the one current place |
| Knowledge base | The Confluence check does not see page comments or pages outside the team's root; many pages of the space outside the root are not indexed, among them some the developer's area depends on |
| Checks | The linter and the setup check do not catch a duplicate ID, a dead `§` reference or a missing required file |
| Friction | A publish is four prompts per repository after your approval in the chat; 38 of the 65 team skills ask; a search whose pattern holds a secret file name is refused |
| Other repositories | The test baseline was measured for the voice gateway only, and the reviewer's checklist is thin for the backend (authentication, authorization). Close both before the first ticket outside the voice gateway |
| Tools | `terraform`, `kubectl` and `lk` are not installed here: an infra ticket cannot be validated on this machine |
| Browser | Whether the LiveKit sign-in survives a restart of the app is still not checked (an open action in `kb/actions.md`) |
| Guard | From a session started above this folder a path given through a glob or a variable can slip the guard's scope test; a tag created and published in one line only asks; the patterns that keep this folder's text out of team repositories would also refuse a team file or ID of the same shape |
