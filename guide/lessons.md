# Why the rules are as they are

The numbers come from two measured builds with earlier variants of this framework: a personal web application, five tasks, 171 minutes of agent work, and a second one on 2026-12-26 and 27, five tasks, 100 minutes. Nothing of this variant is measured yet: the rows marked "expected" are calculations, and the first real project replaces them. `lane.py times` gives the minutes per task. A new row is added by `/claude-setup` when a change comes from a real problem.

| Rule | Why |
|---|---|
| The project is studied once and written down as a map; a task reads the map | A coder read for 1.3 to 4.5 minutes before its first written line, about a quarter of its time. In a project that exists, every task would pay that again. Expected: under a minute per task |
| A script collects the facts before anybody reads | Listing files, counting lines and finding manifests by hand is a dozen commands and their waiting; the script takes two seconds on a project of 6000 lines |
| What can be settled once is settled at connecting; a task asks only before something live | 38 questions were asked during the measured build, nearly all answered with the proposed default |
| The product runs here with its own settings, and the flow tries the change in it | The owner asked for it: a change that only passed tests against stand-ins was still theirs to try by hand, every time. The price is that a mistake can reach what the settings reach, so the card says what is live and five kinds of steps are asked for first |
| A second copy of a live bot is one of the five | Telegram gives the updates of a token to one reader: a copy started here takes them away from the running one |
| The settings files are loaded by the programs and never opened as text | A value that was read is in the context of the model, in the transcript and in every summary of it. The programs need the file, the agents only the names |
| A report and the owner's yes before every commit | The owner asked for it: the commit is theirs, under their name. The script holds the print of the change at the report and refuses to commit without a recorded approval or with code that changed since; the commit check refuses a commit typed in `product/` |
| The approval carries the owner's words | A bare command could be called by an agent in the same breath as the report. A quoted sentence is in the journal for the owner to read, and has to exist in the chat |
| A task that waits is put aside in a stash; each waits on the code without the others | The owner may be away for hours: the next task must not wait for the yes, and the yes for one must not commit another |
| Only the scenarios the change touches | The full suite ran at least 75 times in five tasks of the measured build. An end-to-end walk through everything would repeat that with a browser |
| The allow list names no commit and no push | A rule that lets a commit in `product/` through without a prompt would pass the approval by |
| One coder at a time, in the one working copy | The changes are small. A second working copy needs its own installed packages and settings, and parallel agents keep the machine busy; that cost more than it saved even with five tasks in a chain |
| The independent checker only for risky changes | Checking caused 64 percent of the growth in time; five checks one after another took 29 minutes and returned nothing. The valuable findings came from attacks on what can hurt: a reloaded page that sent a form again, a late answer that erased a newer one |
| Only harm to a user, the data, the money or a secret returns work | Two rounds about points the reviewer called minor cost 14 minutes, the three real returns 11 |
| The touched tests while working; the full checks at most once per task, with a receipt | The full suite ran at least 75 times in five tasks, at least 12 times on code that had just been checked; running tests took 29 of 54 minutes of coding |
| Full checks only when they were green at connecting and take under 120 seconds | A suite that is slow or red before the task says nothing about the task and is waited for every time |
| No test suite for a project that has none; code is never broken on purpose | Writing tests for old code is a project of its own; one round of breaking the code to try the tests took 3 minutes |
| Every command has a limit, enforced by `checks.py limit` | 71 of 100 minutes were waiting for commands. Two commands hung for 36 minutes while the script in them took 3 seconds; the timeout of the tool did not end one of them |
| One call prints what an agent needs to begin (`lane.py brief`) | The reading round above; and a brief of one line cannot go stale |
| The routine is one script (`lane.py`), and it asks the commit check itself | Each task needed about ten calls of the orchestrator. The hook sees only commands that are typed: a commit inside a script would pass unseen |
| The working branch and the push rule are values of the card | The earlier scripts assumed `main` and one rule; an existing project has its own branch, and a push may start its deploy |
| The setup can stand inside the project (`.workflow/`), put there by one pasted prompt | The owner wants no second folder per project and no steps by hand. No link is made in that place: a link from inside a folder to the folder itself is a loop, and tools that walk the tree (a formatter, an image build) would run through it. The scripts take the folder around the setup as the project instead; a line in `.git/info/exclude` hides the setup from git, and the commit check refuses a staged file of it |
| `product/` is a link to the owner's own folder; a clone only for a link or on request | The owner wants the changes where the project already stands, without a copy and without moving it. A clone needs its own packages and settings files, and two copies of one branch go apart. The price: the flow and the owner share one tree, so a task starts only on a clean tree and on the branch of the card, and the link is removed by `lane.py unlink`, never by deleting |
| A task that starts needs a clean tree; a dropped task goes into a stash | The landing commits everything that changed. What stood there before would be committed with it, or lost when a task is given up |
| The state is in files (`kb/tasks.md`) | The orchestrator's context was compressed in the middle of a build; the work went on from the files |
| `py.sh` starts Python | On Windows `python3` can be a store stub that ends with 49. A hook blocks only with exit 2, so the commit check was silently off |
| Scripts read and write UTF-8 explicitly | Under a Russian code page the lint missed a dash and stopped at a Cyrillic letter |
| LF line ends by `.gitattributes` | A shell script with CRLF does not run |
