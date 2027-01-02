#!/usr/bin/env python3
"""Tests of lane.py and of the waves in plan.py: sh .claude/scripts/py.sh .claude/scripts/test_lane.py

Every test gets a temporary working folder with copies of the scripts and of the commit check, a plan, and a product
repository cloned from an empty bare one beside it, so that a push has somewhere to go. The full checks of the product
add a line to a file outside the repository: the real runs are counted. Nothing is left behind.
Prints `lane tests: N of N passed`; exit code 1 when a test fails.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
           GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_EMAIL="test@example.com", LANE_WAIT="1")
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
AWS_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"  # put together here, so that this file holds no line a secret scanner would stop
RULES = """# Demo

## Commands

| Command | What it does |
|---|---|
| `echo installed >> ../../installs.txt` | Install: packages from the lock file |
| `test ! -f RED && echo run >> ../../runs.txt && echo 5 passed` | Full checks: everything |
"""
PLAN = """# Plan: demo

- Stage: building
- Go: 2026-12-27
- Spec: docs/spec.md
- Repository: REMOTE

## Project

- What: a demo

## Assumptions

- Dates are stored in UTC
- Alpha keeps the last ten entries (T-02)
- Beta sorts by name (T-03)

## Boundaries

- `src/a.py`: `alpha(text: str) -> str`

## Coverage

| Feature of the spec | Built in | Walk-through |
|---|---|---|
| Alpha and gamma | T-02, T-04 | |
| Beta | T-03 | |
COVER| A dark theme | not built: the spec calls it optional | |

## Tasks

| ID | Task | Risk | Depends on | Status | Commit |
|---|---|---|---|---|---|
| T-01 | Skeleton | normal | | todo | |
| T-02 | Alpha | high | T-01 | todo | |
| T-03 | Beta | normal | T-01 | todo | |
| T-04 | Gamma | normal | T-02 | todo | |
MORE
### T-01

- Touches: `src/base.py`
- [ ] it starts | expected: a page

### T-02

- Touches: `src/a.py`
- [ ] alpha answers | expected: text

### T-03

- Touches: `src/b.py`
- [ ] beta answers | expected: text

### T-04

- Touches: `src/c.py`
- [ ] gamma answers | expected: text
"""


class Folder:
    """A temporary working folder; product/ is a clone of an empty bare repository, with one commit unless born=False."""

    def __init__(self, temp, born=True, more=""):
        self.temp = Path(temp).resolve()
        self.root, self.remote, self.product = self.temp / "work", self.temp / "remote.git", self.temp / "work" / "product"
        for part, names in (("scripts", ("checks.py", "plan.py", "lane.py")), ("hooks", ("commit_check.py",))):
            (self.root / ".claude" / part).mkdir(parents=True)
            for name in names:
                shutil.copy(str(HERE.parent / part / name), str(self.root / ".claude" / part))
        self.git("init", "-q", "--bare", str(self.remote), folder=self.temp)
        self.git("--git-dir", str(self.remote), "symbolic-ref", "HEAD", "refs/heads/main", folder=self.temp)
        self.git("clone", "-q", str(self.remote), "product", folder=self.root)
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        names = re.findall(r"^### (T-\d+)", more, re.M)
        text = PLAN.replace("COVER", f"| The rest | {', '.join(names)} | |\n" if names else "")
        text = text.replace("REMOTE", self.remote.as_posix()).replace("MORE", more)
        self.write("kb/plan.md", text, self.root)
        if born:
            self.write("CLAUDE.md", RULES)
            self.write("src/shared.py", "MODE = 'start'\n")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "Start")

    def write(self, name, text, folder=None):
        path = (folder or self.product) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def git(self, *args, folder=None):
        done = subprocess.run(["git", *args], cwd=str(folder or self.product), env=ENV, capture_output=True, encoding="utf-8")
        if done.returncode != 0:
            raise AssertionError(f"git {args}: {done.stderr}")
        return done.stdout.strip()

    def call(self, script, *args):
        done = subprocess.run([sys.executable, "-I", "-B", str(self.root / ".claude" / "scripts" / script), *args],
                              cwd=str(self.root), env=ENV, capture_output=True)
        return done.returncode, done.stdout.decode("utf-8") + done.stderr.decode("utf-8")

    def lane(self, *args):
        return self.call("lane.py", *args)

    def work(self, name, files, folder=None):
        """What a coder does: write files into the lane and run its own tests through checks.py."""
        folder = folder or self.root / "local" / "work" / name
        for path, text in files.items():
            self.write(path, text, folder)
        code, out = self.call("checks.py", "run", "--kind", "fast", "--dir", folder.relative_to(self.root).as_posix(), "--", "echo 1 passed")
        expect(code == 0, out)

    def skeleton(self):
        """The first task from its lane to an ok for wave 1."""
        code, out = self.lane("open")
        expect(code == 0 and "T-01 | local/work/T-01 | port 8101" in out and "model opus" in out and "T-02" not in out, out)
        self.work("T-01", {"src/base.py": "BASE = 1\n"})
        for words in (("land", "T-01", "-m", "Add the skeleton"), ("close",), ("verdict", "1", "ok")):
            code, out = self.lane(*words)
            expect(code == 0, out)
        return out

    def plan(self):
        return (self.root / "kb" / "plan.md").read_text(encoding="utf-8")

    def edit_plan(self, old, new):
        expect(old in self.plan(), old)
        self.write("kb/plan.md", self.plan().replace(old, new), self.root)

    def head(self, ref="HEAD"):
        return self.git("rev-parse", ref)

    def pushed(self):
        done = subprocess.run(["git", "--git-dir", str(self.remote), "rev-parse", "-q", "--verify", "refs/heads/main"],
                              capture_output=True, encoding="utf-8", env=ENV)
        return done.stdout.strip()

    def count(self, name):
        path = self.temp / name
        return len(path.read_text().split()) if path.exists() else 0


def expect(condition, what):
    if not condition:
        raise AssertionError(what)


def waves_of_the_plan(f):
    code, out = f.call("plan.py", "check")
    expect(code == 0 and "plan: ok" in out, out)
    code, out = f.call("plan.py", "waves")
    expect("wave 1 (1): T-01" in out and "wave 2 (2): T-02, T-03" in out and "wave 3 (1): T-04" in out and "3 waves" in out, out)
    f.edit_plan("| T-03 | Beta | normal | T-01 |", "| T-03 | Beta | normal | |")
    code, out = f.call("plan.py", "check")
    expect(code == 1 and "T-03: rests on nothing" in out, out)
    f.edit_plan("| T-03 | Beta | normal | |", "| T-03 | Beta | normal | T-01 |")
    f.edit_plan("- `src/a.py`: `alpha(text: str) -> str`", "<!-- names, signatures, data shapes -->")
    code, out = f.call("plan.py", "check")
    expect(code == 1 and "Boundaries is empty" in out, out)


def every_feature_has_a_task_or_a_reason(f):
    def says(part, old, new):
        f.edit_plan(old, new)
        code, out = f.call("plan.py", "check")
        expect(code == 1 and part in out and out.count("ERROR") == 1, f"{part!r} expected in: {out}")
        f.edit_plan(new, old)

    says("Coverage, A dark theme: names no task and no reason", "| not built: the spec calls it optional |", "| not built: |")
    says("Coverage, Beta: T-09 is not in the Tasks table", "| Beta | T-03 | |", "| Beta | T-03, T-09 | |")
    says("T-04: serves no feature under Coverage", "| T-02, T-04 | |", "| T-02 | |")
    says("Coverage, Beta: 2 cells, expected 3", "| Beta | T-03 | |", "| Beta | T-03 |")
    says("Coverage, Beta: walk-through 'fine', expected one of: works, partial", "| Beta | T-03 | |", "| Beta | T-03 | fine |")
    table = f.plan()[f.plan().index("| Feature of the spec"):f.plan().index("## Tasks")]
    says("the section Coverage is empty", table, "<!-- one row per feature -->\n\n")
    f.edit_plan("- Stage: building", "- Stage: finished")
    code, out = f.call("plan.py", "check")
    expect(code == 1 and "Coverage, Beta: no word of the walk-through" in out and "dark theme" not in out, out)
    f.edit_plan("| Beta | T-03 | |", "| Beta | T-03 | not checked |")
    code, out = f.call("plan.py", "check")
    expect("Coverage, Beta" not in out and "Coverage, Alpha and gamma: no word" in out, out)


def long_chain_needs_a_reason(f):
    code, out = f.call("plan.py", "check")
    expect(code == 1 and "5 waves deep (T-01 > T-02 > T-04 > T-05 > T-06), at most 4" in out, out)
    f.edit_plan("- Spec: docs/spec.md", "- Spec: docs/spec.md\n- Long chain: each step needs the stored result of the one before")
    code, out = f.call("plan.py", "check")
    expect(code == 0, out)


LONG = """| T-05 | Delta | normal | T-04 | todo | |
| T-06 | Epsilon | normal | T-05 | todo | |

### T-05

- Touches: `src/d.py`
- [ ] delta answers | expected: text

### T-06

- Touches: `src/e.py`
- [ ] epsilon answers | expected: text
"""
WIDE = "".join(f"| T-{n:02d} | Wide {n} | normal | T-01 | todo | |\n" for n in range(5, 9)) + "".join(
    f"\n### T-{n:02d}\n\n- Touches: `src/{'a.py' if n == 8 else 'w%d.py' % n}`\n- [ ] it answers | expected: text\n" for n in range(5, 9))


def skeleton_is_a_gate_then_four_at_once(f):
    code, out = f.lane("open")
    expect(code == 0 and out.count(" | port ") == 1, out)
    f.work("T-01", {"src/base.py": "BASE = 1\n"})
    code, out = f.lane("land", "T-01", "-m", "Add the skeleton")
    expect(code == 0 and "can start now: none" in out and "a wave is complete and not closed" in out, out)
    code, out = f.lane("close")
    expect(code == 0 and "WAVE 1: T-01" in out and "the only check to wait for" in out and "can start now: none" in out, out)
    code, out = f.lane("open")
    expect(code == 0 and "nothing can start now" in out and "checks still open: wave 1 (pending)" in out, out)
    code, out = f.lane("verdict", "1", "ok")
    expect(code == 0 and not (f.root / "local" / "check" / "wave-1").exists(), out)
    code, out = f.lane("open")  # T-08 shares a file with T-02, and four are the most
    opened = [line.split(" | ")[0] for line in out.splitlines() if " | port " in line]
    expect(code == 0 and opened == ["T-02", "T-03", "T-05", "T-06"], out)
    expect(all((f.root / "local" / "work" / name / "src" / "base.py").is_file() for name in opened), "a lane without the skeleton")
    code, out = f.call("plan.py", "check")
    expect(code == 0, out)
    code, out = f.lane("open")
    expect(code == 0 and "nothing can start now" in out, out)


def land_brings_a_lane_into_the_product(f):
    f.skeleton()
    expect(f.lane("open")[0] == 0, "open")
    lane = f.root / "local" / "work" / "T-02"
    f.write("src/a.py", "def alpha(text):\n    return text\n", lane)
    code, out = f.lane("land", "T-02", "-m", "Add alpha")
    expect(code == 1 and "no green receipt" in out and f.head() == f.pushed(), out)
    f.work("T-02", {})
    before = f.pushed()
    code, out = f.lane("land", "T-02", "-m", "Add alpha")
    expect(code == 0 and "LANDED T-02" in out and "not pushed yet" in out, out)
    expect((f.product / "src" / "a.py").is_file() and f.git("status", "--porcelain") == "", "product after landing")
    expect(f.git("log", "-1", "--format=%s") == "Add alpha" and f.pushed() == before != f.head(), "landing must not push")
    expect(f"| T-02 | Alpha | high | T-01 | done | {f.head()[:10]} |" in f.plan(), f.plan())
    expect(not lane.exists() and f.git("branch", "--list", "work-T-02") == "", "the lane is left behind")
    f.work("T-03", {"src/b.py": "def beta():\n    return 1\n"})
    code, out = f.lane("land", "T-03", "-m", "Add the part of beta that works", "--blocked")
    expect(code == 0 and "| T-03 | Beta | normal | T-01 | blocked |" in f.plan() and (f.product / "src" / "b.py").is_file(), out)


def the_commit_check_runs_inside(f):
    f.skeleton()
    expect(f.lane("open")[0] == 0, "open")
    start = f.head()

    def refused(message, part, files):
        f.work("T-02", files)
        code, out = f.lane("land", "T-02", "-m", message)
        expect(code == 5 and part in out and "Nothing is committed or pushed" in out, out)
        expect(f.head() == start and f.head("work-T-02") == start and "| T-02 | Alpha | high | T-01 | in-progress |" in f.plan(),
               "a refused landing left a commit or a status: " + out)

    refused("Add alpha\n\n" + TRAILER, "AI mark", {"src/a.py": "A = 1\n"})
    refused("Add alpha for T-02", "internal ID", {})
    refused("Add alpha", "secrets file", {"deploy.pem": "x\n"})
    (f.root / "local" / "work" / "T-02" / "deploy.pem").unlink()
    refused("Add alpha", "key or a token", {"src/a.py": f"KEY = '{AWS_KEY}'\n"})
    f.work("T-02", {"src/a.py": "A = 2\n"})
    code, out = f.lane("land", "T-02", "-m", "Add alpha")
    expect(code == 0 and f.git("log", "-1", "--format=%s%b") == "Add alpha", out)


def a_push_asks_the_commit_check_too(f):
    f.skeleton()
    expect(f.lane("open")[0] == 0, "open")
    f.work("T-02", {"src/a.py": "A = 1\n"})
    expect(f.lane("land", "T-02", "-m", "Add alpha")[0] == 0, "land")
    pushed, lane, check = f.pushed(), f.head("work-T-03"), f.root / ".claude" / "hooks" / "commit_check.py"
    for body, part in (("def check(event):\n    return ('deny', 'Commit check: the test says no.')\n", "the test says no"),
                       ("def check(event):\n    raise RuntimeError('broken')\n", "the commit check failed (RuntimeError")):
        check.write_text(body, encoding="utf-8")
        code, out = f.lane("close")
        expect(code == 5 and part in out and f.pushed() == pushed != f.head(), out)
        f.work("T-03", {"src/b.py": "B = 1\n"})
        code, out = f.lane("land", "T-03", "-m", "Add beta")
        expect(code == 5 and part in out and f.head("work-T-03") == lane, out)


def a_conflict_stays_in_its_lane(f):
    f.skeleton()
    expect(f.lane("open")[0] == 0, "open")
    f.work("T-02", {"src/shared.py": "MODE = 'alpha'\n"})
    f.work("T-03", {"src/shared.py": "MODE = 'beta'\n", "src/b.py": "B = 1\n"})
    expect(f.lane("land", "T-02", "-m", "Add alpha")[0] == 0, "land")
    head, lane = f.head(), f.root / "local" / "work" / "T-03"
    code, out = f.lane("land", "T-03", "-m", "Add beta")
    expect(code == 3 and "CONFLICT T-03" in out and "src/shared.py" in out, out)
    expect(f.head() == head and f.git("status", "--porcelain") == "", "the conflict reached product/")
    expect("<<<<<<<" in (lane / "src" / "shared.py").read_text() and "| T-03 | Beta | normal | T-01 | in-progress |" in f.plan(), "the lane")
    code, out = f.lane("open")  # the others go on: T-04 rests on T-02, which is done
    expect(code == 0 and "T-04 | local/work/T-04" in out, out)
    code, out = f.lane("status")
    expect("lane T-03: local/work/T-03, a conflict is being resolved there" in out, out)
    f.work("T-03", {})
    code, out = f.lane("land", "T-03", "-m", "Add beta")
    expect(code == 1 and "conflict marks are left in: src/shared.py" in out, out)
    f.work("T-03", {"src/shared.py": "MODE = 'alpha and beta'\n"})
    code, out = f.lane("land", "T-03", "-m", "Add beta")
    expect(code == 0 and (f.product / "src" / "shared.py").read_text() == "MODE = 'alpha and beta'\n", out)
    expect(f.git("rev-list", "--merges", "--count", "main") == "0" and f.git("log", "-1", "--format=%s") == "Add beta", "the history")
    expect(not lane.exists() and (f.product / "src" / "b.py").is_file(), "after the conflict")


def close_checks_once_and_pushes_main_only(f):
    out = f.skeleton()
    expect(f.pushed() == f.head() and f.count("runs.txt") == 1 and f.count("installs.txt") == 1, "the first close")
    expect(f"- Wave 1 | -..{f.head()[:10]} | T-01 | ok" in f.plan() and "can start now: T-02 Alpha (risk high); T-03 Beta" in out, f.plan())
    code, out = f.lane("close")
    expect(code == 0 and "RECEIPT VALID" in out and f.count("runs.txt") == 1 and f.count("installs.txt") == 1, out)
    expect(f.lane("open")[0] == 0, "open")
    f.work("T-02", {"src/a.py": "A = 1\n", "RED": "x\n"})
    expect(f.lane("land", "T-02", "-m", "Add alpha")[0] == 0, "land")
    pushed = f.pushed()
    code, out = f.lane("close")
    expect(code == 1 and "RED: the full checks fail" in out and f.pushed() == pushed and "- Wave 2" not in f.plan(), out)
    code, out = f.lane("open", "fix-1")
    expect(code == 0 and "fix-1 | local/work/fix-1" in out and "model opus" in out, out)
    (f.root / "local" / "work" / "fix-1" / "RED").unlink()
    f.work("fix-1", {})
    code, out = f.lane("land", "fix-1", "-m", "Remove the file that broke the checks")
    expect(code == 0 and "Same checker: wave check 1, later round. Folder: local/check/wave-1." in out, out)
    expect(f"..{f.head()[:10]} | T-01 | pending" in f.plan() and (f.root / "local" / "check" / "wave-1" / "src").is_dir(), f.plan())
    expect(f.lane("verdict", "1", "ok")[0] == 0, "verdict")
    f.work("T-03", {"src/b.py": "B = 1\n"})
    expect(f.lane("land", "T-03", "-m", "Add beta")[0] == 0, "land")
    code, out = f.lane("close")
    expect(code == 0 and "WAVE 2: T-02, T-03. Launch checker: wave check 2. Folder: local/check/wave-2." in out
           and "beside the next wave" in out, out)
    expect(f.pushed() == f.head() and f.count("runs.txt") == 2 and "| T-02, T-03 | pending" in f.plan(), f.plan())
    expect(f.git("--git-dir", str(f.remote), "for-each-ref", "--format=%(refname)") == "refs/heads/main", "more than main was pushed")
    code, out = f.lane("brief", "wave", "2")
    expect(code == 0 and "Folder: local/check/wave-2" in out and "### T-02 Alpha (risk high" in out and "alpha(text: str)" in out
           and "### T-04" not in out and "src/b.py" in out, out)
    code, out = f.lane("verdict", "2", "returned")
    expect(code == 0 and (f.root / "local" / "check" / "wave-2").is_dir() and "checks still open: wave 2 (returned)" in out, out)
    expect(f.lane("drop", "wave", "2")[0] == 0 and not (f.root / "local" / "check" / "wave-2").exists(), "drop wave")
    code, out = f.lane("verdict", "2", "pending")  # an interrupted check starts again
    expect(code == 0 and (f.root / "local" / "check" / "wave-2" / "src" / "b.py").is_file(), out)
    code, out = f.lane("verdict", "2", "known")
    expect(code == 0 and not (f.root / "local" / "check" / "wave-2").exists(), out)


def an_empty_repository_starts_in_the_product(f):
    code, out = f.lane("open")
    expect(code == 0 and "T-01 | product | port 8101" in out and not (f.root / "local" / "work").exists(), out)
    f.work("T-01", {"CLAUDE.md": RULES, "src/base.py": "BASE = 1\n"}, f.product)
    code, out = f.lane("land", "T-01", "-m", "Add the skeleton")
    expect(code == 0 and f.git("log", "--format=%s") == "Add the skeleton" and "| T-01 | Skeleton | normal | | done |" in f.plan(), out)
    code, out = f.lane("close")
    expect(code == 0 and f.pushed() == f.head() and "WAVE 1: T-01" in out, out)


def brief_status_and_a_lost_lane(f):
    f.skeleton()
    expect(f.lane("open")[0] == 0, "open")
    code, out = f.lane("brief", "T-02")
    for part in ("# Brief: T-02 Alpha", "Folder: local/work/T-02", "Port: 8102", "Risk: high. Wave 2 of 3", "Beside you", "T-03 (src/b.py)",
                 "Dates are stored in UTC", "last ten entries (T-02)", "alpha(text: str) -> str", "- [ ] alpha answers",
                 "Full checks: everything", "src/base.py"):
        expect(code == 0 and part in out, f"{part!r} is missing in: {out}")
    expect("sorts by name" not in out and "gamma answers" not in out, out)
    code, out = f.lane("brief", "ship")
    expect(code == 0 and "Folder: product" in out and "sorts by name (T-03)" in out, out)
    f.write("src/a.py", "A = 1\n", f.root / "local" / "work" / "T-02")
    f.git("worktree", "remove", "--force", str(f.root / "local" / "work" / "T-03"))
    code, out = f.lane("status")
    expect(code == 0 and "lane T-02: local/work/T-02, 1 changed files, not committed" in out
           and "lane T-03: no folder: lane.py open T-03 makes it again" in out and "0 commits not pushed" in out, out)
    code, out = f.lane("open", "T-03")
    expect(code == 0 and (f.root / "local" / "work" / "T-03" / "src" / "base.py").is_file(), out)
    code, out = f.lane("drop", "T-02")
    expect(code == 0 and "| T-02 | Alpha | high | T-01 | todo |" in f.plan() and not (f.root / "local" / "work" / "T-02").exists(), out)
    f.write("local/lane.lock", "", f.root)
    code, out = f.lane("land", "T-03", "-m", "Add beta")
    expect(code == 6 and "busy" in out, out)


TESTS = ((waves_of_the_plan, {}), (every_feature_has_a_task_or_a_reason, {}), (long_chain_needs_a_reason, {"more": LONG}), (skeleton_is_a_gate_then_four_at_once, {"more": WIDE}),
         (land_brings_a_lane_into_the_product, {}), (the_commit_check_runs_inside, {}), (a_push_asks_the_commit_check_too, {}),
         (a_conflict_stays_in_its_lane, {}), (close_checks_once_and_pushes_main_only, {}),
         (an_empty_repository_starts_in_the_product, {"born": False}), (brief_status_and_a_lost_lane, {}))


def attempt(item):
    test, options = item
    temp = tempfile.mkdtemp(prefix="lane-test-")
    try:
        test(Folder(temp, **options))
        return None
    except Exception:
        return f"FAIL {test.__name__}\n{traceback.format_exc()}"
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    only = sys.argv[1:]
    chosen = [item for item in TESTS if not only or item[0].__name__ in only]
    with ThreadPoolExecutor(8) as pool:
        failures = [result for result in pool.map(attempt, chosen) if result]
    for failure in failures:
        print(failure)
    print(f"lane tests: {len(chosen) - len(failures)} of {len(chosen)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
