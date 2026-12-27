# Why the rules are as they are

The numbers come from two measured builds with earlier variants of this framework: a personal web application, five tasks, 171 minutes of agent work, and a second one on 2026-12-26 and 27, five tasks, 100 minutes. Nothing of this variant is measured yet: the rows marked "expected" are calculations, and the first real project replaces them. `lane.py times` gives the minutes per task. A new row is added by `/claude-setup` when a change comes from a real problem.

| Rule | Why |
|---|---|
| The project is studied once and written down as a map; a task reads the map | A coder read for 1.3 to 4.5 minutes before its first written line, about a quarter of its time. In a project that exists, every task would pay that again. Expected: under a minute per task |
| A script collects the facts before anybody reads | Listing files, counting lines and finding manifests by hand is a dozen commands and their waiting; the script takes two seconds on a project of 6000 lines |
| One confirmation at connecting, then no questions | 38 questions were asked during the measured build, nearly all answered with the proposed default |
| One coder at a time, in the one clone | The changes are small. A second working copy needs its own installed packages and settings, and parallel agents keep the machine busy; that cost more than it saved even with five tasks in a chain |
| The independent checker only for risky changes | Checking caused 64 percent of the growth in time; five checks one after another took 29 minutes and returned nothing. The valuable findings came from attacks on what can hurt: a reloaded page that sent a form again, a late answer that erased a newer one |
| Only harm to a user, the data, the money or a secret returns work | Two rounds about points the reviewer called minor cost 14 minutes, the three real returns 11 |
| The touched tests while working; the full checks at most once per task, with a receipt | The full suite ran at least 75 times in five tasks, at least 12 times on code that had just been checked; running tests took 29 of 54 minutes of coding |
| Full checks only when they were green at connecting and take under 120 seconds | A suite that is slow or red before the task says nothing about the task and is waited for every time |
| No test suite for a project that has none; code is never broken on purpose | Writing tests for old code is a project of its own; one round of breaking the code to try the tests took 3 minutes |
| Every command has a limit, enforced by `checks.py limit` | 71 of 100 minutes were waiting for commands. Two commands hung for 36 minutes while the script in them took 3 seconds; the timeout of the tool did not end one of them |
| One call prints what an agent needs to begin (`lane.py brief`) | The reading round above; and a brief of one line cannot go stale |
| The routine is one script (`lane.py`), and it asks the commit check itself | Each task needed about ten calls of the orchestrator. The hook sees only commands that are typed: a commit inside a script would pass unseen |
| The working branch and the push rule are values of the card | The earlier scripts assumed `main` and one rule; an existing project has its own branch, and a push may start its deploy |
| Always a fresh clone, never the user's folder | The user's folder holds uncommitted work, untracked files and the real `.env`. A clone has none of them, so no mistake of an agent can reach them |
| A `.env` in the clone stops every task; nothing is started with real settings | A second copy of a bot with the live token takes the updates away from the running one; a test against the real database changes real data |
| A task that starts needs a clean tree; a dropped task goes into a stash | The landing commits everything that changed. What stood there before would be committed with it, or lost when a task is given up |
| The state is in files (`kb/tasks.md`) | The orchestrator's context was compressed in the middle of a build; the work went on from the files |
| `py.sh` starts Python | On Windows `python3` can be a store stub that ends with 49. A hook blocks only with exit 2, so the commit check was silently off |
| Scripts read and write UTF-8 explicitly | Under a Russian code page the lint missed a dash and stopped at a Cyrillic letter |
| LF line ends by `.gitattributes` | A shell script with CRLF does not run |
