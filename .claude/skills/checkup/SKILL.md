---
name: checkup
description: >-
  Internal checkup for the developer only, nothing for the customer. A plain
  question, in any language, about the project status or where things stand is
  answered with the mode quick: a short status (stage, next step, blockers, urgent
  items) that changes no file. The full run is only for a request to check up, clean
  or reconcile the knowledge base: it finds contradictions and stale facts, fixes the
  mechanical ones, moves closed items to kb/archive/, tidies docs/ after approval,
  checks the Claude setup (report only), settles conflicts with a
  one-question-at-a-time grill, and ends with the same status. The mode
  requirements is for the question whether the list of requirements is complete and
  clear, or whether what is built meets it: before the plan is drafted and before an
  important delivery.
argument-hint: "[quick | requirements]"
---

# /checkup

Mode: `$ARGUMENTS`. `quick`: Steps 1 and 7 only (status; no fixes, no questions, no agent, no file written). `requirements`: §Requirements mode only. Empty: the full run. When you start this skill yourself for a status question, the mode is `quick`.
Reply in the developer's language (`CLAUDE.md` §Always), words first and the ID in brackets after, never an ID alone; files in English. Nothing from this skill goes to the customer: no paste-ready blocks, no messages.

## Step 1: gather (read only what is listed)

- `kb/delivery-plan.md`: assumptions, weeks, milestones mapping, Tasks table.
- `kb/tasks/*.md`: the `Status:` line of each (`grep -n "^- Status:" kb/tasks/*.md`).
- `kb/risks.md` rows not `closed`; `kb/open-questions.md` rows not `answered` or `closed`; `kb/actions.md` rows `open`; `kb/backlog.md` rows with Status `open` and Kind `scope-request` or `finding`; `kb/decisions.md` entries with Status `proposed` (`grep -n -B 1 "^- Status: proposed" kb/decisions.md`).
- The latest file in `kb/worklog/` and the meeting files of the last two working days.
- `product/`: `git status --porcelain` and `git log --oneline -5` (read-only).
- The last entries of `.claude/CHANGELOG.md`.

## Step 2: knowledge base consistency

Check and collect findings; do not fix yet.
- Run `sh .claude/scripts/py.sh .claude/scripts/kb_lint.py` first: it checks cell counts, status words, dangling IDs, dashes and file headers. Its findings are mechanical unless the right fix is unclear.
- Every ID referenced in `kb/` exists in its defining file or in `kb/archive/` (`grep -o -E "\b(FR|NFR|D|Q|X|B|R|TD|BL|T|S|E|P|A)-[0-9]+\b"`).
- Each task's plan row matches its card's `Status:` by the mapping in `.claude/rules/kb-conventions.md` §Task card. A card that is `BLOCKED` on a question now `answered` or `closed` is reported with the line `/task T-NNN`, not fixed.
- Every row of a status table has as many cells as its header (a missing cell shifts `Task` and `Status` one column left). A short row is mechanical when the missing cell is clear from the row text.
- Every backlog row with Kind `finding` and Status `open` has a live owner: its `Task` cell lists at least one T-NNN whose status in `delivery-plan.md` is `todo`, `in-progress` or `blocked`. Otherwise (empty cell, a name such as `developer`, or only `done` or `dropped` tasks) it is an orphan finding: record it with a suggested owner, the live task whose requirements or area fit, or "none fits".
- Every `core` requirement is covered by a task, except rows whose Notes start with `operational` or `process`.
- `answered` questions have their `Affects` applied; closed blockers and resolved discrepancies are not still cited as open elsewhere.
- A `superseded` decision is not cited as in force; a `dropped` task or requirement is not a dependency of a live one.
- Facts with copies (dates of weeks, demos and milestones; names and roles of people; the repository remote and branch): grep each and compare the copies with the file that owns the fact (`kb/README.md` §Where to find what), which is presumed right. Only these are compared; the status says so.
- Stale items: `open` or `deferred` questions whose `Send on` is past; `sent` questions without an answer for more than 2 working days; `open` actions past their due date; `proposed` decisions older than 5 working days; `Last updated` older than 7 days on a file whose facts changed. A task that is later than its week is not a finding (`CLAUDE.md` §Always).
- Status-table cells that grew into a history (more than two sentences, dated episodes): condensation candidates for Step 4.
- Stale content inside append-only files (`decisions.md`, `worklog/`, `meetings/`): a draft or forward-looking section (for example a Prep or a Reply draft) that still offers or plans something a later file or decision has overtaken. A past record that merely describes what was true then is not stale. Never fix it: it is flag-only (see below).

Sort each finding into one of four:
- **Mechanical**: one obviously right fix (status sync, a missing `Affects` update the answer fully settles, `Last updated`, a dangling reference to a renamed ID).
- **Needs the developer**: two readings are possible, or the fix changes scope, plan or a decision; also every orphan finding (options: assign to the suggested T-NNN, keep `open` without a task, drop). Goes to Step 5.
- **Needs the customer**: only the customer can settle it. Becomes a new Q-NN (`open`, `Send on` the next working day); `/daily-prep` picks it up.
- **Flag-only**: stale content in an append-only file. No fix, no archive, no grill, no docs-keeper brief. Record each as: file `§Section`, what is stale (one line), where the current fact lives (ID, file or `§Section`).

## Step 3: setup check (report only)

Run `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` and report what it prints. Then read `CLAUDE.md`, `kb/README.md` and the frontmatter and file references of `.claude/skills/*/SKILL.md`, `.claude/agents/*.md`, `.claude/rules/*.md`. Report:
- a path, skill, agent or section that is referenced but does not exist;
- skills present in `.claude/skills/` but missing in `CLAUDE.md` §Workflow (user-invocable ones), and the reverse;
- an agent's `skills:` entry without a skill folder;
- two instructions that contradict each other (quote both with `file:line`).
Never edit `.claude/` or `CLAUDE.md` here. For each problem give a ready line for a separate session: `/claude-setup <the problem in one sentence>`.

## Step 4: archive closed items

Move a row or entry to `kb/archive/<same file name>` when all hold:
- its status is closed: questions `answered` or `closed`, actions `done` or `dropped`, discrepancies `resolved` or `noted`, risks `closed`, backlog `done` or `dropped`, decisions `superseded by D-NNN`, requirements `dropped`;
- it was closed 5 or more working days ago (the `Answered` date, the date in the closing note, or the superseding decision's date);
- no live item depends on it: no `open` or `sent` question, `open` risk, `in-progress` or `todo` task or `proposed` decision cites it as still pending.

Also list condensation candidates in live rows of status tables: dated history in a `Next action`, `Resolution` or `Answer` cell that no longer matters (keep the current state and the source, drop the narrative). Append-only files are never condensed.

Show the full list (archive moves and condensations, one line each) and apply it after one approval from the developer; the developer may exclude items.

## Step 4b: tidy `docs/` (full run only, never in `quick`)

`/checkup` is the only skill that may propose changes to what already lies in `docs/` (`CLAUDE.md` §Permissions). List the folder (`find docs -type f`) and collect candidates:
- duplicates and download leftovers (names such as `SKILL 2.md`, `... (1).md`);
- a file in the wrong place (a transcript outside `docs/meetings/`, a superseded version outside its `archive/` folder);
- a name that hides what the file is;
- a source in `kb/sources/README.md` whose original is missing from `docs/`, and a file in `docs/` that no source row points to.

Show one list: per item the current path, the proposed action (move to, rename to, delete) and the reason in a few words. Apply only what the developer approves, with one shell command per item (each asks for a confirmation). Never change the content of a file. Deleting needs the developer's explicit yes for that item. After a move or rename, update the path in `kb/sources/README.md` and the source extract's `Original:` line through `docs-keeper`.

## Step 5: grill (only conflicts that need the developer)

One question per message, through the AskUserQuestion tool: the conflict in one or two lines with the IDs and files involved, 2 to 4 options, the recommended option first and marked. At most 5 questions per run; the rest are listed in the status as open for the next run.
After each answer, apply it in Step 6. A choice that is a decision in force from now on becomes a D-NNN (`accepted`, Kind `process` or `scope`, Decided by: the developer, Source: "checkup YYYY-MM-DD").

## Step 6: apply

Launch `docs-keeper` with one brief: the mechanical fixes, the approved archive moves and condensations, the grill answers, the new Q-NN rows. Flag-only items never go into the brief. It follows `.claude/rules/kb-conventions.md`. Then check its result yourself: every moved ID is now in `kb/archive/` and gone from the live file, and the ID check of Step 2 passes.

## Step 7: status (the developer's language, at most 15 lines, chat only)

1. **Stage**: the week (dates), the week's goal, the next demo and the next customer milestone with their dates.
2. **Progress**: tasks `done` and tasks left, as counts. No verdict on pace and no count of remaining days (`CLAUDE.md` §Always).
3. **Now**: every card that is not `DONE`, with its status and what it waits for; uncommitted work in `product/`.
4. **Next**: the task the "Next task rule" picks, or why none is free and the best alternative.
5. **Blockers**: open B-NN with what each waits for.
6. **Urgent**: P0 and P1 questions not answered (and how long they wait), the developer's overdue to-dos (`kb/actions.md`), `proposed` decisions to accept, scope requests waiting for a decision, the next meeting and the command to run before it.
7. **Health** (full run): what was fixed, archived and condensed; what is still open; orphan findings not settled in the grill (one line each: BL-NN, suggested owner); flag-only items (up to 5, one line each: file §Section, current source; then "+N more"); `/claude-setup` lines for setup problems.

## Requirements mode (`/checkup requirements`)

Two passes over `kb/requirements.md`, without the other steps. Pass A always; pass B when `product/` holds code and at least one requirement is `done`. Neither pass says anything about dates or pace.

### Pass A: is the list itself good enough to build from

Read `kb/requirements.md` whole, then `kb/discrepancies.md`, `kb/open-questions.md`, the headings of `kb/decisions.md` and the scope of `kb/overview.md`. `core` rows that are not `dropped` or `done`, all of them in one pass, because most of these defects show only between two rows:
- **vague**: a word nobody can test ("fast", "convenient", "secure", "a lot of", "etc.") without a number or a visible result;
- **contradiction**: two rows, or a row and a decision in force, that cannot both hold; the same thing under two names, or one name for two things;
- **gap**: a flow without its error, its empty state or its end; a role that is named and whose rights are not; data that is created and never changed, shown or deleted by anyone; an outside system without the case that it does not answer; no word on volume, retention or access where the product depends on it;
- **double**: the same requirement twice, which would be built twice.

Check every finding against `kb/open-questions.md` first: asked or answered already is no finding. Then sort:
- the answer stands in a source (`kb/sources/`, a meeting, a decision): the row was written too short; a fix for `docs-keeper`, with the source;
- only the customer knows, and the answer changes what is built: a new Q-NN, `P1`, the working assumption in `Why it matters`, `Affects` with the FR-NN. One question per topic, not per row, with your proposed answer in it, so that the customer can reply with a word. At most 10 per run, those first that change the most; `Send on` spreads them, at most 5 for one day. What is left over is named in the report and comes up again in the next run;
- a sensible default exists and is cheap to change later: no question. The planner makes it an assumed criterion when the task comes.
Never complete a requirement yourself: a number nobody gave is a question, not an edit.

### Pass B: does the product do what the list says

Every `core` requirement with Status `done`, except rows whose Notes start with `operational` or `process`. The card that says PASS and the row that says `done` are claims; they show where to look and prove nothing. The requirement's own words are compared, not the criteria of the card: what got lost between the two is what this pass is for.
1. Where it lives: `kb/architecture.md` and the card of its task (`grep -l -w "FR-NN" kb/tasks/*.md`). Requirements of one area are read together.
2. The cheapest proof that settles it: a test whose assertion you read, with a valid receipt (`sh .claude/scripts/py.sh .claude/scripts/checks.py status --dir product`); otherwise the code, with `file:line`; a request to the local stack only where reading does not settle it. Never the whole suite again.
3. The verdict: `holds`; `missing` (not in the code); `partial` (a part of its words is not there: name the part); `contradicts` (the code does something else); `not checked` (only the customer's systems could show it, or the time was over), with the reason. Every verdict but the last carries its evidence.
4. The other direction: pages, endpoints, jobs and settings of the product that no requirement, decision or backlog row asks for: `unrequested`. It is reported and never removed here: it may be a need nobody wrote down.

Time: about 20 minutes for 40 requirements; look at `date` when you start, and report the rest as `not checked` when it is over.

### Result (the developer's language, at most 20 lines, words first)

Pass A: the questions that will go out, one line each with the proposed answer; the fixes with their source; what was left over. Pass B: the counts per verdict, then one line for each `missing`, `partial`, `contradicts` and `unrequested` with what the user of the product notices. Then one question (AskUserQuestion, or a numbered list when there are more than four): what happens with each finding. The options: a new task, the live task that fits, a backlog row (`finding`), or "it is right as it is" (then the requirement or a decision is corrected, with the developer as the source).

After the answer Step 6, with one brief: the new Q-NN rows, the fixes, the task and backlog rows. A requirement of a `missing`, `partial` or `contradicts` finding that gets a task goes back to `in-progress` with the T-NNN in Notes; the task is its own row at the end of its week, `kb/delivery-plan.md` is not reordered. Questions go out through `/daily-prep`; nothing is sent here.

## Never

Write anything for the customer or send anything; edit product code, `.claude/` or `CLAUDE.md`; change the content of a file in `docs/`, or move, rename or delete one outside Step 4b and without the developer's approval; touch `docs/` in `quick` or `requirements` mode; write a requirement's missing number or rule yourself; remove code or call a requirement met because its card says so; propose a cut or a split because of a date; delete a kb row or entry (archive moves it); rewrite or annotate stale content in an append-only file (flag it); change scope, the plan order or a decision without the developer's answer; run a git command that changes something.
