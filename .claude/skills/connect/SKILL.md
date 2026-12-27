---
name: connect
description: >-
  Connects an existing project to this folder, once: clones it into product/, has the scout study
  it and write the project card and the map, and ends with one message to the user and the working
  rules to confirm. Started only by typing /connect.
argument-hint: "<link or path of the project> | again"
disable-model-invocation: true
---

# /connect: get to know the project

You are the orchestrator, in the main session. You clone, brief the scout and talk to the user; the reading is the scout's. Until the last step you ask nothing.

Argument: `$ARGUMENTS`

| Argument | Do |
|---|---|
| A link or a path, no `kb/project.md` yet | Steps 1 to 5 |
| Nothing or the same project, the card has no date behind `Confirmed:` | From the first step that is missing: `product/` (2), the card and the map (3), the message (4) |
| Nothing, the card is confirmed | `sh .claude/scripts/py.sh .claude/scripts/lane.py status`, in a few lines; daily work is `/task` |
| `again` | The project changed a lot outside this folder: step 3 with the brief "connect again: bring the card and the map up to date", then the user sees only what differs |
| Another project while one is connected | Refuse: one folder holds one project. A second project gets its own copy of this folder |

## 1. The ground

One message: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py`; `git --version`; `git config user.name` and `git config user.email` are set. A problem here is told to the user at once: without it nothing can be committed.

## 2. The clone

The project always comes as a fresh clone into `product/`, which the git of this folder ignores. Never a copy of a folder, never work inside the user's own folder: that one holds their uncommitted changes, their untracked files and the real `.env`. A clone has none of the three, so nothing of the user's can be overwritten, committed by accident or loaded by a test.

- A link: `sh .claude/scripts/py.sh .claude/scripts/checks.py limit 300 -- "git clone <link> product"`.
- A path to a local project that has a remote: clone from that remote, on the branch the user's folder stands on, without printing the link (it may carry a password): `git clone -b "$(git -C <path> branch --show-current)" "$(git -C <path> config --get remote.origin.url)" product`. Then count what the clone cannot have: `git -C <path> status --porcelain | wc -l` (changes that are not committed) and `git -C <path> rev-list --count @{u}..HEAD` (commits that are not pushed). Both numbers go into the message of step 4. These read-only commands are all that ever touches the user's folder.
- A path to a local project without a remote: `git clone --no-hardlinks <path> product`. The push rule is then `none`: the flow commits in the clone, and the user takes the commits with `git pull <this folder>/product <branch>` in their own folder.
- Reading proves no right to push. With a remote: `git -C product push --dry-run origin HEAD` sends nothing and says whether a push would be let in. No: an open point for step 4, and the rule `none` until the user has given access.
- A clone that fails (no access, a wrong link): tell the user what git said, and stop.

## 3. The scout

Launch `scout`: `connect`. It collects the facts with a script, reads what matters, runs the project's own checks where that is safe, writes `kb/project.md` and `kb/map.md` and proposes the working rules. It returns at most 30 lines; keep them, not the files it read.

## 4. The one message

To the user, in their language, short enough to be read in two minutes:

- what the project is, in three to five lines: what it does, the stack, the size, how it runs;
- what was found: how a new version reaches the users; the checks (what was run, how long, the result, what was red before anything was touched); the three to five most fragile places;
- what the clone does not hold: changes that are not committed and commits that are not pushed in the user's own folder (step 2);
- the open points: only those whose answer changes how tasks are done, each with a proposed answer; at most four, through AskUserQuestion; none: say so;
- the working rules to confirm:
  - the branch the work goes to;
  - commit and push: the proposed rule and its reason. `working`: one commit per task, pushed to the working branch. A push that starts a deploy by itself: `separate` (a branch per task, pushed; the user merges) or `none` (commits stay in the clone; the user pushes). The flow never deploys;
  - the style of the commit messages and the name and email they will carry;
  - the checks: the touched tests while working, the full checks once per task when the card names them, nothing started against real services, and what therefore stays for the user to try;
- that from now on a task is one line: `/task <what to change>`, without further confirmations.

## 5. The yes

Write the answers into the card: the rules as confirmed, the settled open points, `- Confirmed: YYYY-MM-DD`. A rule the user changed is written as they said it. Without the date `lane.py start` refuses every task.
