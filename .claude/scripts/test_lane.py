#!/usr/bin/env python3
"""Tests of lane.py and of the rule of the commit check that only lane.py commits in product/:
sh .claude/scripts/py.sh .claude/scripts/test_lane.py

Every test gets a temporary working folder with copies of the scripts and of the commit check, a project card, and a
product repository cloned from a bare one beside it, whose working branch is `master`, so that a push has somewhere
to go. The full checks of the card add a line to a file outside the repository: the real runs are counted. Nothing
is left behind. Prints `lane tests: N of N passed`; exit code 1 when a test fails.
"""
import json
import os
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
CARD = """# Project: demo

- Connected: 2026-12-27
- Confirmed: 2026-12-27
- Repository: https://user:hidden@example.com/demo.git
- Branch: master
- Push: RULE
- Branch prefix: PREFIX

## Project

- What: a demo bot

## Commands

| Command | What it does |
|---|---|
| `test ! -f RED && echo run >> ../../runs.txt && echo 5 passed` | Full checks: everything |
"""


class Folder:
    """A temporary working folder; product/ is a clone of a bare repository with one commit on master. With `link`
    the clone stands apart, as the user's own folder of the project, and product/ is a link to it. With `inside` the
    working folder stands in the top folder of that clone, and the clone itself is the project."""

    def __init__(self, temp, rule="working", prefix="", link=False, inside=False):
        self.temp = Path(temp).resolve()
        self.root, self.remote, self.product = self.temp / "work", self.temp / "remote.git", self.temp / "work" / "product"
        if inside:
            self.product, self.root = self.temp / "project", self.temp / "project" / ".flow"
            self.git("init", "-q", "--bare", str(self.remote), folder=self.temp)
            self.git("clone", "-q", str(self.remote), str(self.product), folder=self.temp)
        for part, names in (("scripts", ("checks.py", "lane.py")), ("hooks", ("commit_check.py",))):
            (self.root / ".claude" / part).mkdir(parents=True)
            for name in names:
                shutil.copy(str(HERE.parent / part / name), str(self.root / ".claude" / part))
        if not inside:
            self.git("init", "-q", "--bare", str(self.remote), folder=self.temp)
        self.git("--git-dir", str(self.remote), "symbolic-ref", "HEAD", "refs/heads/master", folder=self.temp)
        if inside:
            code, out = self.lane("link", "..")
            if code != 0:
                raise AssertionError(out)
        elif link:
            self.own = self.temp / "theirs" / "project"
            self.own.parent.mkdir()
            self.git("clone", "-q", str(self.remote), str(self.own), folder=self.temp)
            code, out = self.lane("link", str(self.own))
            if code != 0:
                raise AssertionError(out)
        else:
            self.git("clone", "-q", str(self.remote), "product", folder=self.root)
        self.git("symbolic-ref", "HEAD", "refs/heads/master")
        self.card = CARD.replace("RULE", rule).replace("PREFIX", prefix)
        self.write("kb/project.md", self.card, self.root)
        self.write("kb/map.md", "# Map\n\n## Modules\n\n- `src/app.py`: the handlers\n", self.root)
        self.write(".gitignore", ".env\n")
        self.write("CLAUDE.md", "# Demo\n\nComments are written in Russian.\n")
        self.write("src/app.py", "MODE = 'start'\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Start")
        self.git("push", "-q", "-u", "origin", "master")

    def write(self, name, text, folder=None):
        path = (folder or self.product) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def git(self, *args, folder=None):
        done = subprocess.run(["git", *args], cwd=str(folder or self.product), env=ENV, capture_output=True, encoding="utf-8")
        if done.returncode != 0:
            raise AssertionError(f"git {args}: {done.stderr}")
        return done.stdout.strip()

    def lane(self, *args):
        done = subprocess.run([sys.executable, "-I", "-B", str(self.root / ".claude" / "scripts" / "lane.py"), *args],
                              cwd=str(self.root), env=ENV, capture_output=True)
        return done.returncode, done.stdout.decode("utf-8") + done.stderr.decode("utf-8")

    def accept(self, name):
        """The change is reported, and the user's yes for it is recorded."""
        for step in (("report", name, "--quick"), ("approve", name, "--", "Yes, take it")):
            code, out = self.lane(*step)
            expect(code == 0, out)

    def last_files(self):
        return self.git("show", "--name-only", "--format=")

    def journal(self):
        return (self.root / "kb" / "tasks.md").read_text(encoding="utf-8")

    def head(self, ref="HEAD"):
        return self.git("rev-parse", ref)

    def remote_refs(self):
        return dict(reversed(line.split()) for line in self.git("--git-dir", str(self.remote), "for-each-ref", "--format=%(objectname) %(refname)",
                                                                folder=self.temp).splitlines())

    def elsewhere(self, name, text):
        """A commit that reaches the remote from another clone, as when the user pushes from their own folder."""
        other = self.temp / "other"
        if not other.is_dir():
            self.git("clone", "-q", str(self.remote), "other", folder=self.temp)
        self.write(name, text, other)
        for words in (("pull", "-q"), ("add", "-A"), ("commit", "-q", "-m", "Change elsewhere"), ("push", "-q", "origin", "master")):
            self.git(*words, folder=other)

    def count(self, name):
        path = self.temp / name
        return len(path.read_text().split()) if path.exists() else 0


def expect(condition, what):
    if not condition:
        raise AssertionError(what)


def a_task_from_its_start_to_the_pushed_branch(f):
    code, out = f.lane("start", "stats", "--", "Add a stats command | for admins")
    expect(code == 0 and "stats | product | branch master | risk normal" in out and "model opus" not in out and "up to date" in out, out)
    expect("| stats | Add a stats command / for admins | normal | in-progress | |" in f.journal() and "- Started: " in f.journal(), f.journal())
    f.write("src/stats.py", "S = 1\n")
    code, out = f.lane("land", "stats", "-m", "Add the stats command")
    expect(code == 1 and "is not reported" in out, out)
    code, out = f.lane("approve", "stats", "--", "ok")
    expect(code == 1 and "has to be reported first" in out, out)
    code, out = f.lane("report", "stats")
    expect(code == 0 and "REPORTED stats" in out and "src/stats.py" in out and "| normal | waiting | |" in f.journal() and f.count("runs.txt") == 1, out)
    start = f.head()
    code, out = f.lane("land", "stats", "-m", "Add the stats command")
    expect(code == 1 and "no approval of the user is recorded" in out and f.head() == start and f.git("status", "--porcelain") != "", out)
    code, out = f.lane("approve", "stats")
    expect(code == 1 and "the user's own words" in out and "- Approved: " not in f.journal(), out)
    expect(f.lane("approve", "stats", "--", "Да, принимаю")[0] == 0 and "the user wrote: Да, принимаю" in f.journal(), "approve")
    code, out = f.lane("land", "stats", "-m", "Добавить команду статистики")
    expect(code == 0 and "pushed to origin master" in out and "src/stats.py" in out, out)
    expect(f.remote_refs() == {"refs/heads/master": f.head()}, "the remote holds something else than master at the new commit")
    expect(f.git("log", "-1", "--format=%s%b") == "Добавить команду статистики" and f.count("runs.txt") == 1, "the message or the count of full runs")
    expect(f"| normal | done | {f.head()[:10]} |" in f.journal() and "- Landed: " in f.journal(), f.journal())
    code, out = f.lane("check")
    expect(code == 0 and "RECEIPT VALID" in out and f.count("runs.txt") == 1, out)
    code, out = f.lane("start", "prices", "--risk", "high", "--", "Change the price list")
    expect(code == 0 and "risk high | model opus" in out, out)
    code, out = f.lane("status")
    expect(code == 0 and "branch master | push working" in out and "hidden" not in out and "in-progress: prices (high)" in out and "1 done" in out, out)
    expect(f.lane("times")[1].count("stats") == 1, "times")


def a_change_after_the_report_needs_a_new_report(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/a.py", "A = 1\n")
    f.accept("alpha")
    start = f.head()
    f.write("src/a.py", "A = 2\n")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 1 and "not the one the user approved" in out and f.head() == start and "| normal | in-progress | |" in f.journal(), out)
    expect(f.lane("report", "alpha", "--quick")[0] == 0, "report")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 1 and "no approval of the user is recorded" in out and f.head() == start, "the approval of the older report still counted: " + out)
    code, out = f.lane("start", "alpha")
    expect(code == 0 and "taken up again" in out and "| normal | in-progress | |" in f.journal(), out)
    f.accept("alpha")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and (f.product / "src" / "a.py").read_text() == "A = 2\n" and f.head() != start, out)


def tasks_wait_side_by_side_and_land_on_their_own(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/a.py", "A = 1\n")
    f.write("src/app.py", "MODE = 'alpha'\n")
    expect(f.lane("report", "alpha", "--quick")[0] == 0, "report")
    code, out = f.lane("start", "beta", "--", "Add beta")
    expect(code == 0 and f.git("status", "--porcelain") == "" and "lane waiting alpha" in f.git("stash", "list"), out)
    f.write("src/b.py", "B = 1\n")
    expect(f.lane("report", "beta", "--quick")[0] == 0, "report")
    code, out = f.lane("status")
    expect("waiting: alpha (normal) Add alpha | put aside | WAITS FOR THE USER'S APPROVAL" in out and "waiting: beta (normal) Add beta | in product/" in out, out)
    code, out = f.lane("report", "alpha", "--quick")
    expect(code == 1 and "does not stand in product/" in out, out)
    code, out = f.lane("show", "alpha")
    expect(code == 0 and "as it was reported" in out and (f.product / "src" / "a.py").is_file() and not (f.product / "src" / "b.py").exists()
           and "| alpha | Add alpha | normal | waiting | |" in f.journal() and "lane waiting beta" in f.git("stash", "list"), out)
    expect(f.lane("approve", "alpha", "--", "alpha is fine")[0] == 0, "approve")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and f.last_files() == "src/a.py\nsrc/app.py", out + f.last_files())
    expect(f.git("status", "--porcelain") == "" and "lane waiting beta" in f.git("stash", "list") and "alpha" not in f.git("stash", "list"), "beta was not kept aside")
    code, out = f.lane("land", "beta", "-m", "Add beta")
    expect(code == 1 and "no approval" in out, out)
    expect(f.lane("approve", "beta", "--", "ok, beta too")[0] == 0, "approve")
    code, out = f.lane("land", "beta", "-m", "Add beta")
    expect(code == 0 and f.last_files() == "src/b.py" and f.git("stash", "list") == "", out)
    expect(f.remote_refs() == {"refs/heads/master": f.head()} and f.git("rev-list", "--count", "HEAD") == "3", "two commits, both pushed")


def a_change_that_waited_and_no_longer_fits(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/app.py", "MODE = 'alpha'\n")
    f.accept("alpha")
    expect(f.lane("start", "beta", "--", "Add beta")[0] == 0, "start")
    f.write("src/app.py", "MODE = 'beta'\n")
    f.accept("beta")
    expect(f.lane("land", "beta", "-m", "Add beta")[0] == 0, "land")
    head = f.head()
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 3 and "no longer fits the code" in out and f.head() == head, out)
    expect("<<<<<<<" in (f.product / "src" / "app.py").read_text() and "| alpha | Add alpha | normal | in-progress | |" in f.journal()
           and "- Conflict: " in f.journal(), f.journal())


def the_commit_check_runs_inside(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    start = f.head()

    def refused(message, part, files):
        for name, text in files.items():
            f.write(name, text)
        f.accept("alpha")
        code, out = f.lane("land", "alpha", "-m", message)
        expect(code == 5 and part in out and "Nothing is committed or pushed" in out, out)
        expect(f.head() == start and "| alpha | Add alpha | normal | waiting | |" in f.journal(), "a refused landing left a commit or a status: " + out)

    refused("Add alpha\n\n" + TRAILER, "AI mark", {"src/a.py": "A = 1\n"})
    refused("Add alpha for T-02", "internal ID", {})
    refused("Add alpha", "secrets file", {"deploy.pem": "x\n"})
    (f.product / "deploy.pem").unlink()
    refused("Add alpha", "working folder", {"kb/map.md": "x\n"})
    shutil.rmtree(str(f.product / "kb"))
    refused("Add alpha", "key or a token", {"src/a.py": f"KEY = '{AWS_KEY}'\n"})
    f.write("src/a.py", "A = 2\n")
    f.accept("alpha")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and f.git("log", "-1", "--format=%s%b") == "Add alpha" and f.count("runs.txt") == 0, out)


def only_the_script_commits_in_the_product(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/a.py", "A = 1\n")
    save, send = "com" + "mit", "pu" + "sh"  # put together here, so that no command line that carries this file is taken for one
    for command, cwd in ((f"git -C product {save} -m 'Add alpha'", f.root), (f"cd product && git add -A && git {save} -m 'Add alpha'", f.root),
                         (f"git {save} -m 'Add alpha'", f.product), (f"git -C product {send} origin master", f.root)):
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}})
        done = subprocess.run([sys.executable, "-I", "-B", str(f.root / ".claude" / "hooks" / "commit_check.py")], input=event.encode("utf-8"),
                              cwd=str(cwd), env=ENV, capture_output=True)
        answer = done.stdout.decode("utf-8")
        expect(done.returncode == 0 and '"deny"' in answer and "only by lane.py" in answer, f"{command}: {answer}{done.stderr.decode('utf-8')}")
    f.accept("alpha")
    code, out = f.lane("land", "alpha", "-m", "Add alpha", "--no-push")
    expect(code == 0 and "not pushed (--no-push)" in out, out)
    pushed, check = f.remote_refs(), f.root / ".claude" / "hooks" / "commit_check.py"
    for body, part in (("def check(event):\n    return ('deny', 'Commit check: the test says no.')\n", "the test says no"),
                       ("def check(event):\n    raise RuntimeError('broken')\n", "the commit check failed (RuntimeError")):
        check.write_text(body, encoding="utf-8")
        code, out = f.lane("push")
        expect(code == 5 and part in out and f.remote_refs() == pushed and pushed["refs/heads/master"] != f.head(), out)


def the_rule_none_commits_and_pushes_nothing(f):
    before = f.remote_refs()
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/a.py", "A = 1\n")
    f.accept("alpha")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and "not pushed: the rule of the card" in out and f.remote_refs() == before and f.head() != before["refs/heads/master"], out)
    code, out = f.lane("push")
    expect(code == 0 and f.remote_refs() == before, out)


def the_rule_separate_pushes_a_branch_per_task(f):
    before = f.head()
    code, out = f.lane("start", "alpha", "--", "Add alpha")
    expect(code == 0 and "branch feature/alpha" in out and f.git("branch", "--show-current") == "feature/alpha", out)
    f.write("src/a.py", "A = 1\n")
    expect(f.lane("report", "alpha", "--quick")[0] == 0, "report")
    code, out = f.lane("start", "beta", "--", "Add beta")
    expect(code == 0 and f.git("branch", "--show-current") == "feature/beta" and not (f.product / "src" / "a.py").exists(), out)
    expect(f.lane("drop", "beta")[0] == 0 and f.git("branch", "--show-current") == "master", "drop")
    expect(f.lane("approve", "alpha", "--", "yes")[0] == 0, "approve")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and "pushed to origin feature/alpha" in out, out)
    expect(f.remote_refs() == {"refs/heads/master": before, "refs/heads/feature/alpha": f.head("feature/alpha")}, str(f.remote_refs()))
    expect(f.git("branch", "--show-current") == "master" and f.head() == before, "product/ did not go back to the untouched working branch")
    code, out = f.lane("push")
    expect(code == 1 and "name the task" in out, out)


def a_start_touches_nothing_it_did_not_make(f):
    f.write("src/app.py", "MODE = 'mine'\n")
    code, out = f.lane("start", "alpha", "--", "Add alpha")
    expect(code == 1 and "no task of the journal made" in out and "mine" in (f.product / "src" / "app.py").read_text(), out)
    f.git("checkout", "-q", "--", "src/app.py")
    f.write("kb/project.md", f.card.replace("- Confirmed: 2026-12-27", "- Confirmed: "), f.root)
    code, out = f.lane("start", "alpha", "--", "Add alpha")
    expect(code == 1 and "not confirmed" in out and not (f.root / "kb" / "tasks.md").exists(), out)
    f.write("kb/project.md", f.card, f.root)
    f.write(".env", "TOKEN=s3cr3t\n")
    code, out = f.lane("start", "alpha", "--", "Add alpha")
    expect(code == 0 and "s3cr3t" not in out, "the project's own settings file, which its git ignores, stopped the start: " + out)
    f.write("src/a.py", "A = 1\n")
    code, out = f.lane("start", "beta", "--", "Add beta")
    expect(code == 1 and "alpha is in progress" in out, out)
    code, out = f.lane("start", "alpha")
    expect(code == 0 and "taken up again" in out and f.journal().count("- Started: ") == 1, out)
    f.accept("alpha")
    code, out = f.lane("land", "alpha", "-m", "Add alpha")
    expect(code == 0 and f.last_files() == "src/a.py" and (f.product / ".env").is_file(), out)
    expect("s3cr3t" not in out + f.lane("brief", "alpha")[1] + f.lane("status")[1], "a value of the settings was printed")


def a_start_brings_the_branch_up_to_date_and_joins_nothing(f):
    f.elsewhere("src/other.py", "O = 1\n")
    code, out = f.lane("start", "alpha", "--", "Add alpha")
    expect(code == 0 and "brought up to date: 1 new commits" in out and (f.product / "src" / "other.py").is_file(), out)
    f.write("src/a.py", "A = 1\n")
    f.accept("alpha")
    expect(f.lane("land", "alpha", "-m", "Add alpha", "--no-push")[0] == 0, "land")
    f.elsewhere("src/other.py", "O = 2\n")
    head = f.head()
    code, out = f.lane("start", "beta", "--", "Add beta")
    expect(code == 1 and "went apart: 1 commits only here, 1 only there" in out and f.head() == head and "| beta |" not in f.journal(), out)
    code, out = f.lane("push")
    expect(code == 4 and "PUSH FAILED" in out and f.head() == head, out)


def a_drop_keeps_the_work_in_a_stash(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("src/app.py", "MODE = 'alpha'\n")
    f.write("src/a.py", "A = 1\n")
    code, out = f.lane("drop", "alpha", "The service gives no test access")
    expect(code == 0 and f.git("status", "--porcelain") == "" and "task alpha, dropped" in f.git("stash", "list"), out)
    expect("| normal | dropped | |" in f.journal() and "The service gives no test access" in f.journal(), f.journal())
    f.git("stash", "pop", "-q")
    expect((f.product / "src" / "a.py").is_file() and "alpha" in (f.product / "src" / "app.py").read_text(), "the stash lost the work")


def red_full_checks_stop_the_report(f):
    expect(f.lane("start", "alpha", "--", "Add alpha")[0] == 0, "start")
    f.write("RED", "")
    f.write("src/a.py", "A = 1\n")
    code, out = f.lane("report", "alpha")
    expect(code == 1 and "RED: the full checks fail" in out and "| in-progress |" in f.journal() and "Reported" not in f.journal(), out)
    (f.product / "RED").unlink()
    f.write("local/lane.lock", "", f.root)
    code, out = f.lane("report", "alpha")
    expect(code == 6 and "busy" in out, out)
    (f.root / "local" / "lane.lock").unlink()
    code, out = f.lane("report", "alpha")
    expect(code == 0 and f.count("runs.txt") == 1, out)


def a_brief_holds_what_an_agent_needs(f):
    code, out = f.lane("brief", "alpha")
    expect(code == 1 and "no task alpha" in out, out)
    expect(f.lane("add", "beta", "--risk", "high", "--", "Refund a payment")[0] == 0 and "| beta | Refund a payment | high | todo | |" in f.journal(), "add")
    expect(f.lane("start", "alpha", "--", "Add alpha to the menu")[0] == 0, "start")
    f.write("src/a.py", "A = 1\n")
    code, out = f.lane("brief", "alpha")
    for part in ("Folder: product", "Branch: master", "- Asked: Add alpha to the menu", "- What: a demo bot", "Full checks: everything",
                 "`src/app.py`: the handlers", "Comments are written in Russian.", "src/a.py", "Start", "You neither commit nor push"):
        expect(part in out, f"the brief lacks {part!r}:\n{out}")
    expect(code == 0 and "hidden" in out, "the card is printed as it is")
    f.write("kb/project.md", "# Project\n\n- Branch: master\n- Push: sometimes\n", f.root)
    code, out = f.lane("status")
    expect(code == 1 and "is not filled" in out, out)


def the_users_own_folder_is_worked_in_place(f):
    own = f.own
    code, out = f.lane("status")
    expect(code == 0 and "itself, no copy" in out, out)
    code, out = f.lane("link", str(own))
    expect(code == 1 and "already connected" in out, out)
    # a task from its start to the pushed branch: the edit and the commit are in the user's folder, there is no second copy
    code, out = f.lane("start", "mode", "--", "Another mode")
    expect(code == 0, out)
    f.write("src/app.py", "MODE = 'next'\n")
    expect((own / "src" / "app.py").read_text(encoding="utf-8") == "MODE = 'next'\n", "the edit is not in the user's folder")
    code, out = f.lane("brief", "mode")
    expect(code == 0 and "link to the user's own folder" in out, out)
    save = "com" + "mit"  # put together here, as above
    for command, cwd in ((f"git -C product {save} -am 'Switch'", f.root), (f"git -C {own.as_posix()} {save} -am 'Switch'", f.root),
                         (f"git {save} -am 'Switch'", own)):
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}})
        done = subprocess.run([sys.executable, "-I", "-B", str(f.root / ".claude" / "hooks" / "commit_check.py")], input=event.encode("utf-8"),
                              cwd=str(cwd), env=ENV, capture_output=True)
        answer = done.stdout.decode("utf-8")
        expect(done.returncode == 0 and '"deny"' in answer and "only by lane.py" in answer, f"{command}: {answer}{done.stderr.decode('utf-8')}")
    f.accept("mode")
    code, out = f.lane("land", "mode", "-m", "Switch the mode")
    expect(code == 0, out)
    expect(f.git("log", "-1", "--format=%s", folder=own) == "Switch the mode", "the commit is not in the user's folder")
    expect(f.remote_refs()["refs/heads/master"] == f.git("rev-parse", "HEAD", folder=own), "not pushed")
    # the user stands on another branch: the start stops and the branch is not left
    f.git("checkout", "-q", "-b", "mine", folder=own)
    code, out = f.lane("start", "next", "--", "The next one")
    expect(code == 1 and "does not leave their branch" in out, out)
    expect(f.git("symbolic-ref", "--short", "HEAD", folder=own) == "mine" and "next" not in f.journal(), "the branch was left")
    f.git("checkout", "-q", "master", folder=own)
    # a task that is open keeps the link; without one the link goes and the folder stays as it is
    expect(f.lane("start", "next", "--", "The next one")[0] == 0, "start")
    f.write("src/b.py", "B = 1\n")
    code, out = f.lane("unlink")
    expect(code == 1 and "next" in out and os.path.lexists(str(f.product)), out)
    expect(f.lane("drop", "next", "not now")[0] == 0, "drop")
    code, out = f.lane("unlink")
    expect(code == 0 and not os.path.lexists(str(f.product)), out)
    expect((own / "src" / "app.py").is_file() and (own / ".git").exists(), "the user's folder was touched by the unlink")
    code, out = f.lane("unlink")
    expect(code == 1 and "no link" in out, out)
    # only the top folder of a repository that stands apart can be linked
    for path, part in ((own / "src", "not the top folder"), (f.temp / "nothing", "no folder"), (f.root, "not the top folder")):
        code, out = f.lane("link", str(path))
        expect(code == 1 and part in out and not os.path.lexists(str(f.product)), out)
    code, out = f.lane("link", str(own))
    expect(code == 0 and f.git("rev-parse", "--show-toplevel").replace("\\", "/").lower().endswith("theirs/project"), out)


def the_setup_stands_inside_the_project(f):
    name = f.root.name
    code, out = f.lane("status")
    expect(code == 0 and "stands inside it" in out, out)
    expect(not os.path.lexists(str(f.root / "product")), "a product/ was made")
    expect(f.git("status", "--porcelain") == "" and name not in f.git("ls-files"), "the project's git sees the setup")
    exclude = (f.product / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    expect(exclude.count(f"/{name}/\n") == 1, exclude)
    # a task from its start to the pushed branch, built in the folder around the setup
    code, out = f.lane("start", "mode", "--", "Another mode")
    expect(code == 0, out)
    f.write("src/app.py", "MODE = 'next'\n")
    code, out = f.lane("brief", "mode")
    expect(code == 0 and "Folder: ..;" in out and "use ../ from here" in out, out)
    save = "com" + "mit"  # put together here, as above
    for command, cwd in ((f"git -C .. {save} -am 'Switch'", f.root), (f"git {save} -am 'Switch'", f.root), (f"git {save} -am 'Switch'", f.product),
                         (f"git -C .. {save} --dry-run -m probe", f.root)):
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}})
        done = subprocess.run([sys.executable, "-I", "-B", str(f.root / ".claude" / "hooks" / "commit_check.py")], input=event.encode("utf-8"),
                              cwd=str(cwd), env=ENV, capture_output=True)
        answer = done.stdout.decode("utf-8")
        expect(done.returncode == 0 and '"deny"' in answer and "only by lane.py" in answer, f"{command}: {answer}{done.stderr.decode('utf-8')}")
    f.accept("mode")
    code, out = f.lane("land", "mode", "-m", "Switch the mode")
    expect(code == 0, out)
    expect(f.git("log", "-1", "--format=%s") == "Switch the mode" and f.last_files() == "src/app.py", f.last_files())
    expect(f.remote_refs()["refs/heads/master"] == f.head() and (f.root / "kb" / "tasks.md").is_file(), "not pushed, or no journal in the setup")
    # a file of the setup that was staged by force never gets into a commit of the project
    expect(f.lane("start", "leak", "--", "Another file")[0] == 0, "start")
    f.write("src/c.py", "C = 1\n")
    f.write("note.txt", "private\n", f.root)
    f.git("add", "-f", f"{name}/note.txt")
    f.accept("leak")
    before = f.head()
    code, out = f.lane("land", "leak", "-m", "Add a file")
    expect(code == 5 and "staged in the project around it" in out and f.head() == before, out)
    # the tie is taken away only without open tasks; the project stays as it is, and the setup stays hidden
    code, out = f.lane("unlink")
    expect(code == 1 and "leak" in out, out)
    expect(f.lane("drop", "leak", "not now")[0] == 0, "drop")
    code, out = f.lane("unlink")
    expect(code == 0 and not (f.root / "local" / "inside").exists() and (f.product / "src" / "app.py").is_file(), out)
    code, out = f.lane("link", "..")
    expect(code == 0, out)
    exclude = (f.product / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    expect(exclude.count(f"/{name}/\n") == 1, exclude)
    (f.root / "kb" / "project.md").unlink()  # as right after the installation, before /connect has written the card
    code, out = f.lane("status")
    expect(code == 0 and "stands inside it" in out and "No project card yet" in out, out)


def a_full_walk_is_due_after_some_landed_tasks(f):
    script = f.root / ".claude" / "scripts" / "lane.py"
    text = script.read_text(encoding="utf-8")
    expect("WALK_EVERY = 10 " in text, "the constant of the reminder")
    script.write_bytes(text.replace("WALK_EVERY = 10 ", "WALK_EVERY = 2 ").encode("utf-8"))
    due = "tasks landed since every main flow of the product was last walked"
    for at, name in enumerate(("alpha", "beta", "gamma")):
        expect(f.lane("start", name, "--", "Add " + name)[0] == 0, "start " + name)
        f.write(f"src/{name}.py", "A = 1\n")
        f.accept(name)
        code, out = f.lane("land", name, "-m", "Add " + name)
        expect(code == 0 and (due in out) == (at == 1), out)  # the second landing reminds; the third comes after the walk
        expect((due in f.lane("status")[1]) == (at == 1), "status after " + name)
        if at == 1:
            code, out = f.lane("walked")
            expect(code == 1 and "what it found" in out and "- Walked:" not in f.journal(), out)
            code, out = f.lane("walked", "--", "4 flows walked,", "none broken")
            expect(code == 0 and "WALKED" in out and ", 2 done: 4 flows walked, none broken\n" in f.journal(), out + f.journal())
            expect(f.journal().index("## Log") < f.journal().index("- Walked:") < f.journal().index("### alpha"), f.journal())
    expect(f.lane("walked", "--", "again")[0] == 0 and f.journal().count("- Walked:") == 2 and "| done |" in f.journal(), f.journal())
    expect(f.lane("times")[1].count("min  ") == 3, "the journal is still read after a walk")


def a_large_task_starts_after_the_agreement(f):
    def line(name, text):
        head = f"### {name}\n\n"
        expect(f.journal().count(head) == 1, f.journal())
        found = f.journal().index(head) + len(head)
        f.write("kb/tasks.md", f.journal()[:found] + text + "\n" + f.journal()[found:], f.root)

    for name in ("first", "second"):
        expect(f.lane("add", name, "--", "Part " + name)[0] == 0, "add " + name)
    line("first", "- Agreement: asked 2026-12-29")
    code, out = f.lane("start", "first")
    expect(code == 1 and "has not agreed to yet" in out and "| todo |" in f.journal() and not f.lane("status")[1].count("in-progress:"), out)
    out = f.lane("status")[1]
    expect("Part first | NOT AGREED YET" in out and "Part second\n" in out, out)
    line("first", "- Agreement: asked 2026-12-29\n- Agreed: 2026-12-29, the user wrote: yes, all of it")
    expect(f.lane("start", "first")[0] == 1, "an agreement asked for again after the yes counts as open")
    f.write("kb/tasks.md", f.journal().replace("yes, all of it\n- Agreement: asked 2026-12-29\n", "yes, all of it\n"), f.root)
    code, out = f.lane("start", "first")
    expect(code == 0 and "NOT AGREED" not in f.lane("status")[1], out)


TESTS = ((a_large_task_starts_after_the_agreement, {}), (a_full_walk_is_due_after_some_landed_tasks, {"rule": "none"}), (a_task_from_its_start_to_the_pushed_branch, {}), (a_change_after_the_report_needs_a_new_report, {}),
         (tasks_wait_side_by_side_and_land_on_their_own, {}), (a_change_that_waited_and_no_longer_fits, {}),
         (the_commit_check_runs_inside, {}), (only_the_script_commits_in_the_product, {}),
         (the_rule_none_commits_and_pushes_nothing, {"rule": "none"}),
         (the_rule_separate_pushes_a_branch_per_task, {"rule": "separate", "prefix": "feature/"}),
         (a_start_touches_nothing_it_did_not_make, {}), (a_start_brings_the_branch_up_to_date_and_joins_nothing, {}),
         (a_drop_keeps_the_work_in_a_stash, {}), (red_full_checks_stop_the_report, {}), (a_brief_holds_what_an_agent_needs, {}),
         (the_users_own_folder_is_worked_in_place, {"link": True}), (the_setup_stands_inside_the_project, {"inside": True}))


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
