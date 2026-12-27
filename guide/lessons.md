# Why the rules are as they are

The numbers come from one measured build with an older edition of this framework: a personal web application, five tasks, 171 minutes of agent work. The rows with "trial" come from a second one, a small web application built with this variant on 2026-12-26 and 27: five tasks, 100 minutes without the deploy. A new row is added by `/claude-setup` when a change comes from a real problem.

| Rule | Why |
|---|---|
| One checkpoint, then no questions | The user wants a finished project. In the measured build 38 questions were asked during the work, nearly all answered with the proposed default |
| The plan is checked for gaps before any code | Checking the spec took 11 percent of the time and about 29 of its 40 points would have become defects |
| One checker instead of a reviewer and a tester | Checking caused 64 percent of the growth in time. The separate tester took 24 percent and found no defect; both ran the same attacks |
| The checker must try to break things | The most valuable findings came from attacks: a check that printed OK with a failing test, a reloaded page that sent a form again, a late answer that erased a newer one |
| Only harm to the user, the data or a secret returns work | Two rounds about points the reviewer called minor cost 14 minutes, the three real returns 11 |
| Receipts for the full checks | The full suite ran at least 75 times in five tasks, at least 12 times on code that had just been checked |
| Time limits, no waiting that cannot change the verdict | One check waited 15 real minutes for something a changed clock would have shown |
| One command for the full checks, one test file while working | The suite grew from 3 to 86 seconds and everybody waited for it; in the trial the "fast" set took 24 seconds and was run again and again |
| The state is in one file | The orchestrator's context was compressed in the middle of the build; the work went on from the files |
| A commit per task, a push per wave | A problem can be traced to its commit; an interrupted run keeps every landed commit and loses at most the tasks in work |
| Every command has a limit, enforced by `checks.py limit` | Trial: 71 of 100 minutes were waiting for commands, 29 were thinking. In the deploy two commands hung for 36 minutes while the script in them took 3 seconds; the timeout of the tool did not end one of them |
| Each merged wave is checked once as a whole, beside the next wave; only the check of the skeleton is waited for | Trial: five checks one after another took 29 minutes and returned nothing. A check per task is also a wait per task. Not measured yet |
| The skeleton first, with the boundaries in one place of the plan; after it up to four tasks at once | Trial: the plan was a chain. 50 of the 54 coding minutes lay one behind the other, so a second lane alone would have saved 4. Not measured yet |
| The full checks run once per wave, on the merged code; a coder runs the tests of its module | Trial: running tests took 29 of the 54 minutes of coding. Not measured yet |
| One call prints what an agent needs to begin (`lane.py brief`) | Trial: a coder read for 1.3 to 4.5 minutes before its first written line, about a quarter of its time |
| Deploy files and README are written beside the tasks | Trial: they came last, and nothing else could run meanwhile |
| The routine is one script (`lane.py`), and it asks the commit check itself | Handing work over took seconds, but each task needed about ten calls of the orchestrator. The hook sees only commands that are typed: a commit inside a script would pass unseen |
| The commit check knows the two-digit task IDs of the plan | It came from the solo variant with three digits: `T-03` in a commit message passed |
| The deploy comes from a template | Trial: 645 lines of scripts written from nothing, and a practice server for them: 75 minutes, not finished |
| Tests for the main scenario of a feature and for money, access and data; code is never broken on purpose | Trial: running tests took 29 of the 54 minutes of coding; one round of breaking the code to try the tests took 3 minutes |
| The usual start command of the stack, `uv` for Python | Trial: a starter of our own that made environments cost most of the 18 minutes of the first task; `pip` took 20 to 40 seconds each time |
| `plan.py` writes a clock for every step | The numbers above had to be dug out of session logs |
| `py.sh` starts Python | On Windows `python3` can be a store stub that ends with 49. A hook blocks only with exit 2, so the commit check was silently off |
| Scripts read and write UTF-8 explicitly | Under a Russian code page the lint missed a dash and stopped at a Cyrillic letter |
| LF line ends by `.gitattributes` | A shell script with CRLF does not run |
