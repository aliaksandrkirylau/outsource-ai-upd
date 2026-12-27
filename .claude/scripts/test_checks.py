#!/usr/bin/env python3
"""Tests of checks.py: sh .claude/scripts/py.sh .claude/scripts/test_checks.py

Every test copies checks.py into a temporary working folder with a product repository and runs it as a
command. The checked command adds a line to a file outside the repository, so that the number of real runs is
counted. Nothing is left behind. Prints `checks tests: N of N passed`; exit code 1 when a test fails.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
           GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_EMAIL="test@example.com")
GREEN = "echo run >> ../../runs.txt && echo 5 passed"


class Folder:
    """A temporary working folder; product/ is a repository with one commit."""

    def __init__(self, temp, repository=True):
        self.root, self.runs_file = Path(temp).resolve() / "work", Path(temp).resolve() / "runs.txt"
        self.product = self.root / "product"
        (self.root / ".claude" / "scripts").mkdir(parents=True)
        shutil.copy(str(HERE / "checks.py"), str(self.root / ".claude" / "scripts"))
        self.write("src/app.py", "print('hello')\n")
        self.write("old.py", "x = 1\n")
        self.write(".gitignore", ".env\nbuild/\n")
        if repository:
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "Start")

    def write(self, name, text):
        (self.product / name).parent.mkdir(parents=True, exist_ok=True)
        (self.product / name).write_bytes(text.encode("utf-8"))

    def git(self, *args, folder=None):
        subprocess.run(["git", *args], cwd=str(folder or self.product), env=ENV, check=True, capture_output=True)

    def call(self, *args):
        done = subprocess.run([sys.executable, "-I", "-B", str(self.root / ".claude" / "scripts" / "checks.py"), *args],
                              cwd=str(self.root), env=ENV, capture_output=True)
        return done.returncode, done.stdout.decode("utf-8") + done.stderr.decode("utf-8")

    def run(self, *command, kind="full", options=()):
        return self.call("run", "--kind", kind, *options, "--", *(command or (GREEN,)))

    def runs(self):
        return self.runs_file.read_text().count("run") if self.runs_file.exists() else 0

    def receipts(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in (self.root / "local" / "checks").glob("*.json")]


def expect(condition, what):
    if not condition:
        raise AssertionError(what)


def green_is_reused(f):
    code, out = f.run()
    expect(code == 0 and "5 passed" in out and "RECEIPT WRITTEN: full green" in out, out)
    code, out = f.run()
    expect(code == 0 and out.startswith("RECEIPT VALID: full green at ") and "5 passed" in out and f.runs() == 1, out)
    receipt = f.receipts()[0]
    expect(set(receipt) == {"command", "dir", "kind", "exit_code", "started", "seconds", "fingerprint", "reusable", "output_tail"}, receipt)
    expect(receipt["dir"] == "product" and receipt["output_tail"] == ["5 passed"], receipt)


def survives_the_commit(f):
    f.write("src/app.py", "print('changed')\n")
    f.write("src/new.py", "y = 1\n")
    (f.product / "old.py").unlink()
    f.run()
    f.git("add", "-A")
    expect(f.run()[1].startswith("RECEIPT VALID"), "after git add")
    f.git("commit", "-q", "-m", "Change")
    expect(f.run()[1].startswith("RECEIPT VALID") and f.runs() == 1, "after git commit")


def every_change_counts(f):
    f.run()
    steps = (lambda: f.write("src/app.py", "print('hullo')\n"), lambda: f.write("src/new.py", ""),
             lambda: f.write("src/тест.py", "1\n"), lambda: f.write("src/тест.py", "2\n"),
             lambda: (f.product / "old.py").unlink(), lambda: (f.product / "src/new.py").rename(f.product / "src/newer.py"))
    for number, step in enumerate(steps, 2):
        step()
        out = f.run()[1]
        expect("RECEIPT WRITTEN" in out and f.runs() == number, "step %d: %s" % (number, out))


def undone_change_counts_as_the_same_code(f):
    f.run()
    f.write("src/app.py", "print('hullo')\n")
    f.write("src/app.py", "print('hello')\n")
    expect(f.run()[1].startswith("RECEIPT VALID"), "the content is the same again")


def ignored_files_do_not_count(f):
    f.run()
    f.write(".env", "A=1\n")
    f.write("build/out.js", "x\n")
    expect(f.run()[1].startswith("RECEIPT VALID"), "an ignored file changed")
    code, out = f.run(options=("--force",))
    expect(code == 0 and "RECEIPT WRITTEN" in out and f.runs() == 2, "--force: " + out)


def kind_command_and_folder_are_part_of_the_receipt(f):
    f.run()
    expect("RECEIPT WRITTEN" in f.run(kind="fast")[1], "another kind")
    expect("RECEIPT WRITTEN" in f.run(GREEN + " again")[1], "another command")
    expect("RECEIPT WRITTEN" in f.run("echo run >> ../../../runs.txt", options=("--dir", "product/src"))[1], "another folder")
    f.write("old.py", "x = 2\n")
    expect("RECEIPT WRITTEN" in f.run("echo run >> ../../../runs.txt", options=("--dir", "product/src"))[1],
           "a change elsewhere in the repository")
    expect(f.runs() == 5, f.runs())


def red_is_recorded_and_not_reused(f):
    command = "echo run >> ../../runs.txt; echo 1 failed; exit 3"
    for number in (1, 2):
        code, out = f.run(command)
        expect(code == 3 and "RECEIPT WRITTEN: full red, exit code 3" in out and f.runs() == number, out)
    receipt = f.receipts()[0]
    expect(receipt["exit_code"] == 3 and receipt["reusable"] is False and receipt["output_tail"] == ["1 failed"], receipt)
    f.run()
    expect(f.run(GREEN + "; exit 1", options=("--force",))[0] == 1, "a red run")


def red_after_green_wins(f):
    command = "echo run >> ../../runs.txt; test ! -e build/red"
    expect(f.run(command)[0] == 0, "green first")
    f.write("build/red", "x")
    expect(f.run(command, options=("--force",))[0] == 1, "then red on the same code")
    expect("RECEIPT VALID" not in f.run(command)[1] and f.runs() == 3, "the green receipt is gone")


def change_during_the_run(f):
    code, out = f.run("echo x >> src/app.py; echo x > made.txt")
    expect(code == 0 and "NOT REUSABLE" in out and "made.txt" in out and "src/app.py" in out, out)
    f.git("checkout", "-q", "--", ".")
    (f.product / "made.txt").unlink()
    expect("RECEIPT VALID" not in f.run("echo x >> src/app.py; echo x > made.txt")[1], "it must run again")


def budget(f):
    code, out = f.run("sleep 1", options=("--budget", "0.2"))
    expect(code == 0 and out.count("OVER BUDGET: full took ") == 1 and "the budget is 0.2 s" in out, out)
    code, out = f.run("echo fine", options=("--budget", "60"))
    expect(code == 0 and "OVER BUDGET" not in out, out)


def limit(f):
    started = time.monotonic()
    code, out = f.call("limit", "2", "--", "echo begin; (sleep 6; echo late > late.txt) & sleep 30")
    expect(code == 124 and "begin" in out and "TIME LIMIT" in out and time.monotonic() - started < 15, out)
    code, out = f.call("limit", "20", "--", "sleep 12 & echo ready; exit 7")
    expect(code == 7 and "ready" in out and "TIME LIMIT" not in out and time.monotonic() - started < 15, "waited for a background process: " + out)
    code, out = f.run("sleep 30", options=("--limit", "1"))
    expect(code == 124 and f.receipts()[0]["reusable"] is False, out)
    expect(f.call("limit", "5", "--", "git push")[0] == 2, "a push inside")
    time.sleep(max(0, 9 - (time.monotonic() - started)))
    expect(not (f.root / "late.txt").exists(), "a child of the stopped command went on")


def commit_and_push_are_refused(f):
    for command in (("git", "commit", "-m", "x"), ("npm test && git push",), ("git -C . push origin main",)):
        code, out = f.run(*command)
        expect(code == 2 and "refused" in out and not f.receipts(), out)


def words_and_shell_strings(f):
    code, out = f.run("printf", "[%s]\\n", "a b", "c'd", "$HOME", "*.py")
    expect(code == 0 and "[a b]\n[c'd]\n[$HOME]\n[*.py]\n" in out, out)
    code, out = f.run("printf '%s\\n' \"a  b\" 'Привет' && ls *.py")
    expect(code == 0 and "a  b\nПривет\nold.py\n" in out, out)
    expect(any("Привет" in r["output_tail"] for r in f.receipts()), "UTF-8 in the receipt")
    knows = subprocess.run(["sh", "-c", "(set -o pipefail) 2>/dev/null"], capture_output=True).returncode == 0 if shutil.which("sh") else True
    expect(not knows or f.run("false | cat")[0] == 1, "a failure in front of a pipe")
    expect(f.run("no-such-command-here")[0] == 127, "a missing command")


def tail_is_short(f):
    f.run("i=0; while [ $i -lt 40 ]; do i=$((i+1)); echo line $i; done")
    expect(f.receipts()[0]["output_tail"] == ["line %d" % n for n in range(26, 41)], f.receipts())


def status(f):
    expect("no receipts" in f.call("status")[1], "empty")
    f.run()
    f.run("exit 4", kind="fast")
    code, out = f.call("status", "--dir", "product")
    expect(code == 0 and "VALID: full green at" in out and "not valid: fast (red, exit code 4)" in out, out)
    f.write("src/app.py", "")
    expect("not valid: full (the code changed since)" in f.call("status")[1], "after a change")


def wrong_use(f):
    for args in (("run", "--kind", "full", "--"), ("run", "--", "ls"), ("run", "--kind", "full", "--dir", "nowhere", "--", "ls")):
        expect(f.call(*args)[0] == 2, args)


def damaged_receipt(f):
    f.run()
    next((f.root / "local" / "checks").glob("*.json")).write_text("{broken")
    expect("RECEIPT WRITTEN" in f.run()[1] and f.runs() == 2, "a damaged receipt is no receipt")


def no_repository(f):
    for number in (1, 2):
        code, out = f.run()
        expect(code == 0 and "NO RECEIPT: product: it is not a git repository" in out and f.runs() == number, out)
    expect(f.run("exit 5")[0] == 5 and not f.receipts(), "the exit code")
    (f.root / ".gitignore").write_text("product/\nlocal/\n")  # the working folder is a repository, product/ is not one yet
    f.git("init", "-q", folder=f.root)
    code, out = f.run()
    expect(code == 0 and "ignores this folder" in out and f.runs() == 3 and not f.receipts(), out)


TESTS = [green_is_reused, survives_the_commit, every_change_counts, undone_change_counts_as_the_same_code, ignored_files_do_not_count,
         kind_command_and_folder_are_part_of_the_receipt, red_is_recorded_and_not_reused, red_after_green_wins, change_during_the_run,
         budget, limit, commit_and_push_are_refused, words_and_shell_strings, tail_is_short, status, wrong_use, damaged_receipt, no_repository]


def attempt(test):
    with tempfile.TemporaryDirectory() as temp:
        try:
            test(Folder(temp, repository=test is not no_repository))
            return ""
        except Exception as error:
            where = "" if isinstance(error, AssertionError) else traceback.format_exc()
            return "FAIL %s: %s %s" % (test.__name__, str(error)[:600], where)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        failures = [line for line in pool.map(attempt, TESTS) if line]
    for line in failures:
        print(line)
    print("checks tests: %d of %d passed" % (len(TESTS) - len(failures), len(TESTS)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
