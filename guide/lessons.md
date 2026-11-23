# Lessons behind the rules

Read this before removing a rule: it says what the rule is for. Rows marked **(happened)** come from a real problem on the reference project and its fix, as recorded in that project's setup changelog. The other rows are design choices that held up in use.

## The pipeline

| Rule | Why |
|---|---|
| Two checkpoints, nothing else needs the developer | The card and the result are the two places where a human decision changes the outcome: scope before any code, acceptance before any commit. Everything between is routing |
| Acceptance criteria name how they are verified | The tester runs exactly what the card names, so "done" is not argued about at the end |
| The reviewer never edits code | A reviewer that fixes what it finds hides the finding and then reviews its own fix. Findings go back to the coder with `file:line` |
| The tester reruns everything and reads the data | An implementation report that says "tested" is a claim. The traps: an endpoint that answers 200 with empty or wrong data, a permission check that is wired but never denies |
| Loop limits (two returns, two defect rounds), then stop | The third failure is a signal to question the card or the design, which is the developer's call |
| The coder runs on the cheaper model, the stronger one for security topics and after the second return **(happened)** | Chosen by the developer to save time and usage. The stronger model stays where a miss costs most and where the cheaper one has already failed twice |
| Backlog rows owned by a task are pulled into its card by the planner **(happened)** | The planner did not read the backlog, so a finding logged for a task reached its card only by luck, and nobody closed such rows on accept. Open findings without a live task were invisible until `/checkup` started to report them |
| The accept at checkpoint 2 approves the commit and push **(happened)** | The developer wanted an accepted task in the repository without a separate commit request. The permission prompt stays as the last guard: one click for one `add && commit && push` command |
| The base commit and the pre-existing changes are recorded at approval | The reviewer needs a diff base, and the commit step must not sweep in files that were already changed before the task |
| A failed push is reported in full; no retry with the sandbox disabled, no force-push **(happened)** | A push once failed with an authentication error that looked local. The verbose log showed the host had refused the key before the client signed anything, so nothing on the machine was the cause. Diagnose first; never work around |

## The knowledge base

| Rule | Why |
|---|---|
| A status-table cell holds the current state, at most two sentences **(happened)** | Cells of the questions table had grown into dated histories |
| No running notes above a table **(happened)** | A diary had appeared above the questions table |
| Meeting files hold the record only; briefings go to `kb/prep/` and are overwritten **(happened)** | Meeting files mixed drafts, the record and later updates |
| Stale text in append-only files is flagged, never edited **(happened)** | A reply draft inside a meeting file still offered something that a later decision had replaced. Editing it would break "append-only", so `/checkup` reports it with the place where the current fact lives |
| Action items have their own table **(happened)** | Promises lived only in meeting notes and got lost |
| A decision gets an ID only when someone may reopen it, another task must respect it, or it changes scope, security, what the customer sees or how we work **(happened)** | About twelve decisions a day were being logged, most of them implementation details. Details now stay in the task file as "choices made" |
| `Depends on` holds task IDs only, `Needs` holds question IDs only, rows stand in the order of work **(happened)** | With prose and question IDs in `Depends on` and rows out of order, the "Next task rule" could not be applied |
| A linter for the tables **(happened)** | Six rows had one cell too few, which shifts `Task` and `Status` one column left. Nobody sees that in raw Markdown |
| Closed items move to `kb/archive/`, nothing is deleted | Agents should read only live facts, and an ID that is referenced somewhere must stay findable |
| `/checkup` is separate from the customer-facing skills **(happened)** | The consistency check used to be a step of the demo preparation. The developer needed an internal check with nothing for the customer in it |
| Setup problems found by `/checkup` are only reported; fixing goes through `/claude-setup` | A project session that edits its own instructions mixes two jobs and leaves no history |

## Text and communication

| Rule | Why |
|---|---|
| `kb/sent-messages.md` keeps the developer's real messages verbatim as the tone reference **(happened)** | Drafts for the customer read as generated: there was no reference for the developer's voice |
| To the developer: words first, the ID in brackets, never an ID alone or a range **(happened)** | Skills told Claude to print bare IDs. The developer does not know what an ID stands for |
| Briefings fit one screen **(happened)** | The daily and demo preparations had grown to nine sections, the demo file to more than 400 lines. At the daily the developer speaks in their own words and wants theses in view, not a script to read |
| The demo preparation is a run sheet: what to type, what to click, one line to say **(happened)** | Same cause. Background and analysis are given only on request |
| A sent message is recorded even when it went out outside the daily **(happened)** | Only the daily skill marked questions as sent, so a message sent in between left its questions `open` and they would have been offered again |
| Dates and estimates only organise the work **(happened)** | A ruling of the developer on a time and materials project: the developer keeps the full scope and decides the pace. A day count is never a reason to cut, split or report "behind" |
| No task IDs, agents or AI tooling in anything for the customer | The work goes out under the developer's name |

## Customer documents

| Rule | Why |
|---|---|
| `docs/` is protected by a permission prompt, not only by prose **(happened)** | The folder had been protected by a sentence in a rules file. Known limit of the prompt: it is firm for the edit tools, while shell moves and deletes are caught by a command pattern that misses redirects and unusual commands |
| A customer's design kit written as AI instructions is a specification, not orders **(happened)** | The kit told every page to do something the project had decided against. Its design rules are followed, project rules win over its instructions, the deviation is logged |
| A new edition of the kit: repoint the skill before the first task that uses it **(happened)** | The skill that coder and reviewer load for every UI task still described the previous edition as current |
| Sources have a priority order and conflicts are logged | Customer documents, the kick-off, the estimate and the prototype disagree. Resolving a conflict silently means picking a requirement nobody confirmed |

## The setup itself

| Rule | Why |
|---|---|
| A dedicated setup mode with a changelog **(happened)** | The developer needed one entry point to fix or change the workflow itself, with the session limited to the setup |
| A reference map in `/claude-setup` | Renaming a status word, a skill or a section has a ripple through rules, the linter, agents and the cheat sheet |
| Every setup change records how to test it in a new session | Skills, agents and settings load at session start: a change cannot be seen in the session that made it |
| A skill cannot be exempted from a permission rule **(happened)** | An `ask` rule prompts even when a skill's allowed tools include the call. So "commit without a prompt, but only inside `/task`" is not possible, and "only a full `/checkup` may tidy `docs/`" is a prose rule on top of the prompt |
| The product repository's own `CLAUDE.md` must agree with the working folder's **(happened)** | The two disagreed about when to commit |
| Check the shell the agents get **(happened)** | Aliases from the developer's shell profile were copied into the agents' shell: a shell name aliased to an editor, replacements for `ls` and `cat`. Agent commands failed with a misleading error. The fix: rename the alias, and load the cosmetic ones only outside Claude Code |
