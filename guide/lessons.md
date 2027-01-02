# Lessons behind the rules

Read this before removing a rule: it says what the rule is for. Rows marked **(happened)** come from a real problem met while this setup or its team variant was used, and its fix. The other rows are design choices that held up in use. A new row is added by `/claude-setup` when a change comes from a real problem.

## The pipeline

| Rule | Why |
|---|---|
| Two checkpoints, nothing else needs the developer | The card and the result are the two places where a human decision changes the outcome: scope before any code, acceptance before any commit. Everything between is routing |
| Acceptance criteria name how they are verified | The tester runs exactly what the card names, so "done" is not argued about at the end |
| The reviewer never edits code | A reviewer that fixes what it finds hides the finding and then reviews its own fix. Findings go back to the coder with `file:line` |
| The tester proves each criterion by its level: reads the automated test, runs the system where a run is the proof, always runs access, money and data loss **(happened)** | "Rerun everything" was measured on a real build: 41 of 171 minutes, 151 criteria, no defect found. An implementation report that says "tested" is still a claim. The traps: an endpoint that answers 200 with empty or wrong data, a permission check that is wired but never denies |
| At most two blocking rounds, then stop | The third failure is a signal to question the card or the design, which is the developer's call |
| The coder runs on the cheaper model, the stronger one for security topics and after the second return **(happened)** | Chosen by the developer to save time and usage. The stronger model stays where a miss costs most and where the cheaper one has already failed twice |
| Backlog rows owned by a task are pulled into its card by the planner **(happened)** | The planner did not read the backlog, so a finding logged for a task reached its card only by luck, and nobody closed such rows on accept. Open findings without a live task were invisible until `/checkup` started to report them |
| The accept at checkpoint 2 approves the commit and push **(happened)** | The developer wanted an accepted task in the repository without a separate commit request. The permission prompt stays as the last guard: one click for one `commit && push` command. The files are staged in a call of their own before it, so that the commit check sees what is staged |
| The base commit and the pre-existing changes are recorded at approval | The reviewer needs a diff base, and the commit step must not sweep in files that were already changed before the task |
| A failed push is reported in full; no retry with the sandbox disabled, no force-push **(happened)** | A push once failed with an authentication error that looked local. The verbose log showed the host had refused the key before the client signed anything, so nothing on the machine was the cause. Diagnose first; never work around |
| A task is `DONE` only after its commit and push succeeded **(happened)** | The accept used to set `DONE` first and publish afterwards, so a failed push left a closed card and a plan row marked done for work that was only on the developer's machine |
| Every status a flow can hand to an agent is a status that agent accepts **(happened)** | Remarks at checkpoint 2 were sent to the coder after the card had become `READY-FOR-CHECK`, while the coder was told to stop unless the card was `CONFIRMED` or `IN-PROGRESS`. Each file was right alone; the loop was dead. Walk every loop through all the files that take part in it |
| A card in work is resumed by its status | A session can end anywhere between the checkpoints, and nothing told the next one where a card in work stood. `/task T-NNN` reads the card's status and its last round and goes on at that point; every brief then says that an earlier run may have been cut off |
| A block has a way back | A blocking question set the card to `BLOCKED: Q-NN`, and the answer reset only the plan row: nothing restored the card. The card keeps the status it was blocked from and returns to it when the question is answered or closed |
| A rule about what goes out is checked by a hook, not only written | "The developer's identity only, no co-author trailer, no AI mark, no internal ID, no secret file" stood in prose, and the commit message was composed after the accept and committed unseen. A rule nothing checks is not a rule: `.claude/hooks/commit_check.py` reads every `git commit` and `git push` before it runs and refuses it with the reason |
| What the commit check cannot read it asks about, and when it breaks it blocks | A check that passes what it does not understand (a message built while the command runs), or lets every commit through when it crashes, guards nothing, and nothing in the conversation shows it |
| A prompt appears where something leaves or is destroyed, not on every step of a flow already approved **(happened)** | Where each step of an approved flow stopped for a prompt, the prompts became clicks without reading, and one that mattered looked like the rest. The developer approves the card and the result; the accepted task then goes out as one command behind one prompt |
| An approval is bound to the text, not to the conversation **(happened)** | An accept typed in a new session published texts the developer had read in another one, and a text rewritten after the approval went out unseen. The commit message is shown at checkpoint 2, stored in the card and used unchanged after the accept; the permission prompt shows it once more |
| A red baseline can be the machine, not the code **(happened)** | Unit tests once failed because a configuration file on the developer's machine did not parse; with a clean one they passed. A baseline is recorded with its cause, so the tester judges the change and not the laptop |
| A case the product must handle and no source covers is an assumed criterion with a question **(happened)** | "A gap becomes a criterion only with a source" cannot be followed when the code has to do something: the planner wrote invented behaviour into unmarked criteria, and the questions behind them reached no table, so the daily never raised them. Now the criterion carries `(assumed)`, the question is logged at approval, and the linter checks both |
| A remark that changes a behaviour rewrites its criterion **(happened)** | The card kept the old wording beside the remark that replaced it. A later reader or a resumed tester would verify the old text |
| The customer line of the day report is written when it is true **(happened)** | A bullet saying users can now do something was written before the developer accepted, and an agent filled the hours with the full day. The bullet now comes with the accept, and only `/worklog` sets the hours |
| A status question changes nothing | The checkup's description sent "where does the project stand" to the full run, which fixes, archives and asks questions. A question about the status runs `/checkup quick`: read and report |

| The path follows the risk level of the card **(happened)** | Every task went through every role: a database layer and a public endpoint cost the same. In the measured build a task grew four times dearer in five tasks, and 64 percent of the growth was checking |
| A high-risk card is reviewed before any code **(happened)** | The cheapest protection of that build: 11 percent of the time, and about 29 of 40 points would have become defects |
| The reviewer must try to break the change **(happened)** | The best findings came from attacks that only the brief asked for: a check that printed OK with a failing test, a reloaded page that sent a form again, a late answer that erased a newer one. A checklist of style and limits does not find them |
| Reviewer and tester run at the same time, on the same code **(happened)** | One always waited for the other. Hostile input belongs to the reviewer and the criteria to the tester, because both used to do both. The working tree is shared, so experiments run in a copy |
| Notes do not start a second review **(happened)** | Two rounds about points the reviewer itself called minor cost 14 minutes, the three real returns 11 |
| A receipt instead of a repeated full run **(happened)** | The full suite ran at least 75 times in five tasks, at least 12 times on code that had just passed. The receipt is written by `checks.py`, not by an agent, and it is bound to the content of the files: the code is uncommitted until the accept, so a commit hash would prove nothing |
| Fast and full checks, with a target time **(happened)** | The suite grew from 3 to 86 seconds and every role waited for it |
| Time limits for the checking roles **(happened)** | A tester waited 15 real minutes for a deadline that a controlled clock would have reached at once |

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
| The current structure of the product has its own file, `kb/architecture.md`, replaced in place | The shape of the system lived in an append-only decision log and in the code, so every agent rebuilt "what exists now" from history on every task. A file that grows a section per task becomes a second history: rows are replaced, the reasons stay in the decision log |
| A field of a shared file has one writer **(happened)** | The card's status was written by the orchestrator by one file and by the docs-keeper by another, so each could overwrite the other. The skill, the card template and the router now name one writer per field |
| A value or a verdict that several readers need stands in one table all of them read **(happened)** | Two notes gave different answers to the same question and a script knew a third list. Project values stand in `CLAUDE.md` §Project and status words in `.claude/rules/kb-conventions.md`; everything else cites them |
| Agents fill the knowledge base in parallel only where each file has one writer **(happened)** | A first fill by several agents at once held because every table with running numbers had exactly one writer and the other files did not cite those numbers. Two writers of one numbered table take the same ID |
| A green check says what it checked, nothing more **(happened)** | "All checks clean" stood next to facts that cited sources nobody had read. The description of a check lists what it covers (the header of `kb_lint.py`), and a check is extended when an audit finds what it missed |
| An agent reads what its role needs **(happened)** | Every agent run began with a large block of fixed reading, a third of it files that were already loaded. Agents read sections by role (`kb_section.py`) and no file twice |
| `/checkup` is separate from the customer-facing skills **(happened)** | The consistency check used to be a step of the demo preparation. The developer needed an internal check with nothing for the customer in it |
| The requirements are read as one list before the plan, and compared with the code before a delivery | The planner sees the requirements of one task, so a contradiction between two tasks or a case nobody described comes up after the first of them is built. And `done` follows from the accept of a card: what got lost between the requirement and the card's criteria was never looked for. Both checks are taken from Spec Kit (`analyze`, `checklist`, `converge`). It is a mode of its own, run when it pays: inside every checkup or every task it would only cost time |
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
| Stack knowledge lives in the product repository's `CLAUDE.md`, never in the agents | Where the rules of one stack were written into the agents, the setup could not move to another product without rewriting them, and the same rule stood in several prompts. One conventions file read by every agent has one place to change; a stack pack (`guide/stack-packs/`) is only a filled-in copy of that file |
| The first command in a copied setup is the setup check | A placeholder left unfilled or a hook that is not wired fails silently: the session works, and the rule that depended on it does not. `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` names both before the first task |
| Start steps run in an order where each one can finish, and a refusal on purpose names the manual step **(happened)** | A step asked for a clean setup check before the steps that fill the files it reported, and the first setup of the product repository stopped on commands the settings deny with no document saying who runs them |
| An optional part is removed in one documented step, and a check finds what dangles **(happened)** | Deleting an optional skill left references in agents, guides and an empty frontmatter key. Mentions now say "when the project has it", and the setup check reports a listed skill that does not exist |
| Python is started through `py.sh`, a hook that fails must block **(happened)** | On Windows `python3` was a store stub that ends with 49. A hook blocks only with exit 2, so the commit check was off and nothing showed it; the manual even promised the opposite. Now the launcher tries each Python, and every failure of the wiring becomes exit 2 |
| Scripts name UTF-8 for every file, `.gitattributes` keeps LF **(happened)** | Under a Russian code page the lint missed a planted dash and stopped at a Cyrillic letter; a shell script with CRLF does not run |
| Check the shell the agents get **(happened)** | Aliases from the developer's shell profile were copied into the agents' shell: a shell name aliased to an editor, replacements for `ls` and `cat`. Agent commands failed with a misleading error. The fix: rename the alias, and load the cosmetic ones only outside Claude Code |
| Every command has a limit, and the steps have a clock **(happened)** | In a measured run 71 of 100 minutes were waiting for commands and 29 thinking. Two hanging commands took 36 minutes while the script in them needed 3 seconds, and the timeout of the tool did not end one of them. `checks.py limit` ends a command with its children; `clock.py` keeps the minutes, which had to be dug out of session logs before |
