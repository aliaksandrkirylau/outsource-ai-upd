# Why the rules are as they are

The numbers come from one measured build with an older edition of this framework: a personal web application, five tasks, 171 minutes of agent work. A new row is added by `/claude-setup` when a change comes from a real problem.

| Rule | Why |
|---|---|
| One checkpoint, then no questions | The user wants a finished project. In the measured build 38 questions were asked during the work, nearly all answered with the proposed default |
| The plan is checked for gaps before any code | Checking the spec took 11 percent of the time and about 29 of its 40 points would have become defects |
| One checker instead of a reviewer and a tester | Checking caused 64 percent of the growth in time. The separate tester took 24 percent and found no defect; both ran the same attacks |
| The checker must try to break things | The most valuable findings came from attacks: a check that printed OK with a failing test, a reloaded page that sent a form again, a late answer that erased a newer one |
| Only harm to the user, the data or a secret returns work | Two rounds about points the reviewer called minor cost 14 minutes, the three real returns 11 |
| Receipts for the full checks | The full suite ran at least 75 times in five tasks, at least 12 times on code that had just been checked |
| Time limits, no waiting that cannot change the verdict | One check waited 15 real minutes for something a changed clock would have shown |
| Fast and full checks | The suite grew from 3 to 86 seconds and everybody waited for it |
| The state is in one file | The orchestrator's context was compressed in the middle of the build; the work went on from the files |
| A commit and a push per task | A problem can be traced to its commit, and an interrupted run loses at most one task |
| Tasks run one after another | Two at a time were not measured; merges and a busy machine can cost what they save |
| `py.sh` starts Python | On Windows `python3` can be a store stub that ends with 49. A hook blocks only with exit 2, so the commit check was silently off |
| Scripts read and write UTF-8 explicitly | Under a Russian code page the lint missed a dash and stopped at a Cyrillic letter |
| LF line ends by `.gitattributes` | A shell script with CRLF does not run |
