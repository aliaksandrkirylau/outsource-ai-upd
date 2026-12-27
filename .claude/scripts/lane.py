#!/usr/bin/env python3
"""The routine around a task in a connected project, one call per step. One task at a time works in product/, the
clone of the project, on the branch the project card names; nothing of this folder ever enters that repository.

  L="sh .claude/scripts/py.sh .claude/scripts/lane.py"
  $L status                                    the rules of the card, the state of product/, the open tasks
  $L add <name> [--risk high] -- "<text>"      a task for later (todo): several given at once are written down first
  $L start <name> [--risk high] [-- "<text>"]  begin or take up again: product/ clean, on its branch and up to date, the clock
  $L brief <name>                              everything an agent needs: the task, the card, the map, the state of the code
  $L check                                     the project's full checks once, when the card names them; a green receipt is reused
  $L land <name> -m "<message>" [--quick] [--no-push]   full checks (not with --quick), commit, push by the rule, done
  $L push [<name>]                             push what is committed, by the rule of the card (after a failed push)
  $L drop <name> ["<reason>"]                  give a task up: its changes go into a stash of product/, nothing is deleted
  $L times                                     minutes per landed task

<name> is a short lower-case word for the task (stats-command). The card is kb/project.md: `- Branch:` is the working
branch as the project names it, `- Push:` is `working` (commit and push to that branch), `none` (commit only) or
`separate` (a branch per task, `- Branch prefix:` plus the name, pushed; the working branch is never pushed).
The full checks are the row `Full checks` of the card's section Commands; no such row: none are run.

Exit codes: 0 done; 1 refused, with the reason; 4 committed and not pushed; 5 the commit check said no; 6 busy.

The commit check hook sees only git commit and git push typed as commands, never one inside a script. So this script
asks commit_check.py itself, with the very command line it is about to run, before every commit and push, and stops
when the answer is anything but a pass. It never forces, never skips hooks, never touches the identity or a remote,
never merges or rebases what went apart, and never touches a change it did not see being made: a tree that is not
clean when a task starts, or a .env in product/, stops the start.
"""
from __future__ import annotations

import contextlib
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / ".claude" / "scripts"), str(ROOT / ".claude" / "hooks")]
import checks  # noqa: E402
import commit_check  # noqa: E402

PRODUCT, LOCK = ROOT / "product", ROOT / "local" / "lane.lock"
CARD, MAP, TASKS = ROOT / "kb" / "project.md", ROOT / "kb" / "map.md", ROOT / "kb" / "tasks.md"
NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,40}")
ROW = re.compile(r"^\| *([a-z0-9][a-z0-9-]*) *\|(.*?)\| *(normal|high) *\| *(todo|in-progress|done|dropped) *\| *([0-9a-f]*) *\|[ \t]*$", re.M)
REAL = re.compile(r"(?:^|/)\.env(?:\.(?!example$|template$|sample$|dist$)[\w.-]+)?$")
RULES = ("working", "none", "separate")
BUDGET, LIMIT = 120, 300  # seconds for the full checks: over the first is a line in the output, at the second they are stopped
CLOCK = "%Y-%m-%d %H:%M"
ME = "sh .claude/scripts/py.sh .claude/scripts/lane.py"
JOURNAL = """# Tasks

The journal of this project, written by lane.py. Status: `todo`, `in-progress`, `done`, `dropped`.

| Name | Task | Risk | Status | Commit |
|---|---|---|---|---|

## Findings

<!-- Seen on the way and not fixed, one line each, with the file. The user decides. -->

## Log
"""


class Stop(Exception):
    def __init__(self, text: str, code: int = 1):
        super().__init__(text)
        self.code = code


def git(folder: Path, *args: str, **more) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, encoding="utf-8", errors="replace", **more)


def out(folder: Path, *args: str) -> str:
    done = git(folder, *args)
    if done.returncode != 0:
        raise Stop(f"git {' '.join(args[:2])} failed in product/: {(done.stderr or done.stdout).strip()[:400]}")
    return done.stdout.strip("\n")


def now() -> str:
    return datetime.now().strftime(CLOCK)


def plain(text: str) -> str:
    return re.sub(r"<!--.*?-->\n?", "", text, flags=re.S).strip()


# ---------------------------------------------------------------- the card and the journal

def card() -> str:
    if not CARD.is_file():
        raise Stop("no kb/project.md: this folder has no project yet. Start with /connect <link or path>")
    return CARD.read_text(encoding="utf-8")


def field(text: str, label: str) -> str:
    found = re.search(rf"^- {re.escape(label)}:[ \t]*(.*)$", text, re.M)
    value = found.group(1).strip() if found else ""
    return "" if "<" in value else value


def rules(text: str = "") -> tuple[str, str, str]:
    """The working branch, the push rule and the prefix of task branches, from the card."""
    text = text or card()
    branch, rule = field(text, "Branch"), field(text, "Push").split(" ")[0]
    if not branch or rule not in RULES:
        raise Stop("kb/project.md: `- Branch:` or `- Push:` is not filled (Push is working, none or separate)")
    return branch, rule, field(text, "Branch prefix")


def command_of(label: str) -> str:
    """The command of a row of the card's section Commands whose description starts with the label."""
    found = re.search(rf"^\|\s*`([^`\n]+)`\s*\|\s*{label}\b", card(), re.M | re.I)
    return found.group(1).replace("\\|", "|").strip() if found and "<" not in found.group(1) else ""


def tasks() -> str:
    return TASKS.read_text(encoding="utf-8") if TASKS.is_file() else JOURNAL


def write_tasks(text: str) -> None:
    TASKS.parent.mkdir(parents=True, exist_ok=True)
    TASKS.write_bytes(text.encode("utf-8"))


def rows(text: str) -> list[dict]:
    return [{"name": m.group(1), "task": m.group(2).strip(), "risk": m.group(3), "status": m.group(4), "commit": m.group(5),
             "span": m.span()} for m in ROW.finditer(text)]


def row_of(text: str, name: str) -> dict | None:
    return next((row for row in rows(text) if row["name"] == name), None)


def set_row(text: str, name: str, status: str = "", commit: str = "", risk: str = "") -> str:
    row = row_of(text, name)
    if row is None:
        raise Stop(f"no task {name} in kb/tasks.md")
    commit = commit or row["commit"]
    line = f"| {name} | {row['task']} | {risk or row['risk']} | {status or row['status']} | {commit + ' ' if commit else ''}|"
    return text[:row["span"][0]] + line + text[row["span"][1]:]


def add_row(text: str, name: str, task: str, risk: str) -> str:
    task = " ".join(task.replace("|", "/").split())
    found = rows(text)
    head = re.search(r"^\|---.*$", text, re.M)
    if not found and not head:
        raise Stop("kb/tasks.md has no task table: restore its head line and the line of dashes")
    at = found[-1]["span"][1] if found else head.end()
    short = task if len(task) <= 100 else task[:97] + "..."
    return text[:at] + f"\n| {name} | {short} | {risk} | todo | |" + text[at:].rstrip("\n") + f"\n\n### {name}\n\n- Asked: {task}\n"


def section(text: str, name: str) -> "re.Match[str] | None":
    return re.search(rf"^### {re.escape(name)}[ \t]*\n(.*?)(?=^##|\Z)", text, re.S | re.M)


def note(text: str, name: str, line: str) -> str:
    found = section(text, name)
    if not found:
        return text.rstrip("\n") + f"\n\n### {name}\n\n{line}\n"
    rest = text[found.end():]
    return text[:found.start()] + found.group(0).rstrip("\n") + "\n" + line + "\n" + ("\n" + rest if rest else "")


@contextlib.contextmanager
def lock(wait: float = float(os.environ.get("LANE_WAIT", "20"))):
    """One call at a time changes product/ and the journal."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    end = time.monotonic() + wait
    while True:
        try:
            handle = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - LOCK.stat().st_mtime > 900:  # left by a call that died
                    LOCK.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > end:
                raise Stop("busy: another lane.py call works on product/ (the full checks may be running). Repeat this call in a moment", 6)
            time.sleep(0.3)
    os.close(handle)
    try:
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            LOCK.unlink()


# ---------------------------------------------------------------- product/

def allowed(*args: str) -> None:
    """Ask the commit check about the git call this script is about to make; stop unless it passes."""
    command = " ".join(shlex.quote(word) for word in ("git", "-C", PRODUCT.as_posix(), *args))
    try:
        verdict = commit_check.check({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(ROOT)})
    except Exception as error:  # fail closed, like the hook
        raise Stop(f"the commit check failed ({type(error).__name__}: {error}). Nothing is committed or pushed by this call", 5)
    if verdict:
        raise Stop(f"{verdict[1]} Nothing is committed or pushed by this call: fix the cause, then the same call again", 5)


def repository() -> None:
    if not (PRODUCT / ".git").exists():
        raise Stop("product/ is no repository: /connect <link or path> first")


def here() -> str:
    return git(PRODUCT, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip() or "(no branch)"


def changes() -> list[str]:
    return [line for line in out(PRODUCT, "status", "--porcelain").splitlines() if line.strip()]


def real_settings() -> list[str]:
    """Settings files in product/ that git does not track: the clone came without them, so the user put them there."""
    listed = git(PRODUCT, "status", "--porcelain", "--ignored").stdout.splitlines()
    return [line[3:].strip('"') for line in listed if line[:2] in ("??", "!!") and REAL.search(line[3:].strip('"'))]


def sync(branch: str) -> str:
    """Bring the working branch up to date by a fast forward; what went apart is the user's to join."""
    if "origin" not in out(PRODUCT, "remote").split():
        return "no remote: nothing to bring up to date"
    try:
        done = git(PRODUCT, "fetch", "-q", "origin", branch, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), timeout=40)
        problem = "" if done.returncode == 0 else (done.stderr or done.stdout).strip()[-200:]
    except subprocess.TimeoutExpired:
        problem = "no answer in 40 seconds"
    if problem:
        return f"NOTE the remote was not read ({problem}): the task starts from the local state"
    if git(PRODUCT, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}").returncode != 0:
        return f"{branch} is not on the remote yet"
    ahead, behind = out(PRODUCT, "rev-list", "--left-right", "--count", f"HEAD...origin/{branch}").split()
    if behind == "0":
        return f"up to date with origin/{branch}" + (f"; {ahead} commits here are not pushed" if ahead != "0" else "")
    if ahead != "0":
        raise Stop(f"{branch} here and on the remote went apart: {ahead} commits only here, {behind} only there. The flow neither merges nor "
                   "rebases them: the user joins them (git -C product pull --rebase), then the same call again")
    out(PRODUCT, "merge", "-q", "--ff-only", f"origin/{branch}")
    return f"brought up to date: {behind} new commits from origin/{branch}"


def script(*args: str, limit: float) -> subprocess.CompletedProcess:
    """Run checks.py with the Python that runs this script."""
    call = [sys.executable, "-X", "utf8", "-I", "-B", str(ROOT / ".claude" / "scripts" / "checks.py"), *args]
    try:
        return subprocess.run(call, cwd=str(ROOT), capture_output=True, encoding="utf-8", errors="replace", timeout=limit + 60)
    except subprocess.TimeoutExpired:  # checks.py stops the command itself; this is the net below it
        return subprocess.CompletedProcess(call, checks.TIMED_OUT, f"TIME LIMIT: no end after {limit + 60:g} s", "")


def full_checks() -> int:
    """Run the project's full checks when the card names them; 0 when they are green or there are none."""
    command = command_of("Full checks")
    if not command:
        print("No full checks in the card (kb/project.md, section Commands): the tests the coder ran are the check.")
        return 0
    done = script("run", "--kind", "full", "--budget", str(BUDGET), "--limit", str(LIMIT), "--dir", "product", "--", command, limit=LIMIT)
    print("\n".join(done.stdout.splitlines()[-(8 if done.returncode == 0 else 40):]))
    return done.returncode


def push(rule: str, target: str) -> str:
    """Push one branch by the rule of the card; the text says what happened. Raises Stop when nothing was pushed."""
    if rule == "none":
        return "not pushed: the rule of the card is to commit only"
    if "origin" not in out(PRODUCT, "remote").split():
        return "not pushed: product/ has no remote"
    args = ("push", "origin", target) if rule == "working" else ("push", "-u", "origin", target)
    allowed(*args)
    try:
        done = git(PRODUCT, *args, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), timeout=120)
        problem = "" if done.returncode == 0 else (done.stderr or done.stdout).strip()[-400:]
    except subprocess.TimeoutExpired:
        problem = "no answer in 120 seconds"
    if problem:
        raise Stop(f"PUSH FAILED: {problem}\nThe commit stays local. The remote moved ahead: the next start brings the branch up to date, "
                   f"or the user joins what went apart. No access: the user gives it. Then: {ME} push", 4)
    return f"pushed to origin {target}"


# ---------------------------------------------------------------- the steps

def add(name: str, risk: str, task: str) -> int:
    with lock():
        text = tasks()
        if row_of(text, name):
            raise Stop(f"a task {name} is in the journal already: take another name")
        write_tasks(add_row(text, name, task, risk or "normal"))
    print(f"added {name}: todo")
    return 0


def start(name: str, risk: str, task: str) -> int:
    with lock():
        text = card()
        branch, rule, prefix = rules(text)
        if not field(text, "Confirmed"):
            raise Stop("the working rules are not confirmed yet (kb/project.md, `- Confirmed:`): /connect ends with the user's yes")
        repository()
        journal = tasks()
        row = row_of(journal, name)
        busy = [r["name"] for r in rows(journal) if r["status"] == "in-progress" and r["name"] != name]
        if busy:
            raise Stop(f"{busy[0]} is in progress: one task at a time works in product/. Land it or drop it first")
        if row is None and not task:
            raise Stop(f"no task {name} in the journal: give its text after --")
        if row and row["status"] == "done":
            raise Stop(f"{name} is done ({row['commit']}): a follow-up is a task with a name of its own")
        real = real_settings()
        if real:
            raise Stop(f"a settings file stands in product/ ({', '.join(real[:3])}). The clone came without it, so it holds the user's real "
                       "values: a test here would run against real services. Nothing is read or started. The user takes it out of product/, "
                       "then the same call again")
        resumed, target, state = bool(row and row["status"] == "in-progress"), (prefix + name if rule == "separate" else branch), "taken up again"
        if not resumed:
            dirty = changes()
            if dirty:
                raise Stop(f"product/ holds {len(dirty)} changed or new files that no task of the journal made ({', '.join(line[3:] for line in dirty[:5])}). "
                           "They are the user's: nothing is touched. The user commits them or takes them out, then the same call again")
            if here() != branch:
                out(PRODUCT, "checkout", "-q", branch)
            state = sync(branch)
            if rule == "separate":
                known = git(PRODUCT, "rev-parse", "-q", "--verify", "refs/heads/" + target).returncode == 0
                out(PRODUCT, "checkout", "-q", *((target,) if known else ("-b", target)))
        if row is None:
            journal = add_row(journal, name, task, risk or "normal")
        journal = set_row(journal, name, "in-progress", risk=risk)
        if not resumed:
            journal = note(journal, name, f"- Started: {now()}")
        write_tasks(journal)
        row = row_of(journal, name)
    print(" | ".join(filter(None, [name, "product", f"branch {target}", f"risk {row['risk']}", "model opus" if row["risk"] == "high" else ""])))
    print(state)
    print(f"One coder. Its brief: Task {name}. Begin with: {ME} brief {name}")
    return 0


def land(name: str, message: str, quick: bool, push_now: bool) -> int:
    with lock():
        branch, rule, prefix = rules()
        repository()
        journal = tasks()
        row = row_of(journal, name)
        if not row or row["status"] != "in-progress":
            raise Stop(f"{name} is not in progress")
        target = prefix + name if rule == "separate" else branch
        if here() != target:
            raise Stop(f"product/ is on {here()}, the task belongs on {target}: nothing is committed")
        if not changes():
            raise Stop("nothing to land: product/ holds no change")
        if not quick and full_checks() != 0:
            raise Stop("RED: the full checks fail with this change. Nothing is committed. The same coder gets the output; then the same call again")
        out(PRODUCT, "add", "-A")
        files = out(PRODUCT, "diff", "--cached", "--name-status").splitlines()
        allowed("commit", "-m", message)
        done = git(PRODUCT, "commit", "-q", "-m", message)
        if done.returncode != 0:
            raise Stop(f"the commit failed, perhaps a hook of the project said no: {(done.stderr or done.stdout).strip()[-600:]}")
        commit = out(PRODUCT, "rev-parse", "HEAD")
        began = re.findall(r"^- Started: ([\d: -]+)$", section(journal, name).group(0) if section(journal, name) else "", re.M)
        minutes = f", {round((datetime.now() - datetime.strptime(began[-1], CLOCK)).total_seconds() / 60)} min" if began else ""
        write_tasks(note(set_row(journal, name, "done", commit[:10]), name, f"- Landed: {now()}{minutes}"))
        result, code = "not pushed (--no-push)", 0
        if push_now:
            try:
                result = push(rule, target)
            except Stop as stop:
                result, code = str(stop), stop.code
        if rule == "separate":
            out(PRODUCT, "checkout", "-q", branch)
    print(f"LANDED {name}: {commit[:10]} on {target}, {len(files)} files" + (": " + ", ".join(line.split("\t")[-1] for line in files[:12]) if files else ""))
    print(result)
    return code


def push_again(name: str) -> int:
    with lock():
        branch, rule, prefix = rules()
        repository()
        if rule == "separate" and not name:
            raise Stop("the rule is a branch per task: name the task whose branch is pushed")
        print(push(rule, prefix + name if rule == "separate" else branch))
    return 0


def drop(name: str, reason: str) -> int:
    with lock():
        branch, rule, _ = rules()
        repository()
        journal = tasks()
        row = row_of(journal, name)
        if not row or row["status"] not in ("todo", "in-progress"):
            raise Stop(f"{name} is not open")
        kept = "it had no change"
        if row["status"] == "in-progress":
            if changes():
                label = f"task {name}, dropped {now()}"
                out(PRODUCT, "stash", "push", "-u", "-q", "-m", label)
                kept = f"its changes are kept in a stash of product/ named `{label}` (git -C product stash list)"
            if here() != branch:
                out(PRODUCT, "checkout", "-q", branch)
        write_tasks(note(set_row(journal, name, "dropped"), name, f"- Dropped: {now()}. {reason or 'No reason given'}. Then: {kept}"))
    print(f"dropped {name}: {kept}")
    return 0


def status() -> int:
    text = card()
    branch, rule, prefix = rules(text)
    print(f"Repository: {re.sub(r'//[^/@]+@', '//', field(text, 'Repository'))} | branch {branch} | push {rule}"
          + (f" {prefix}<name>" if rule == "separate" else "") + f" | confirmed: {field(text, 'Confirmed') or 'NOT YET'}")
    if not (PRODUCT / ".git").exists():
        print("product/: no repository yet")
    else:
        behind = git(PRODUCT, "rev-list", "--count", f"origin/{branch}..{branch}")
        print(f"product/: {git(PRODUCT, 'rev-parse', '--short', 'HEAD').stdout.strip() or 'no commit'} on {here()}, {len(changes())} changed files, "
              + (f"{behind.stdout.strip()} commits not pushed" if behind.returncode == 0 else "nothing to compare with on the remote"))
        for name in real_settings():
            print(f"WARNING a settings file stands in product/: {name}. No task starts while it is there")
    found = rows(tasks())
    for row in found:
        if row["status"] in ("in-progress", "todo"):
            print(f"{row['status']}: {row['name']} ({row['risk']}) {row['task']}")
    print(f"tasks: {sum(r['status'] == 'done' for r in found)} done, {sum(r['status'] == 'dropped' for r in found)} dropped"
          + ("; last done: " + ", ".join(f"{r['name']} {r['commit']}" for r in [r for r in found if r["status"] == "done"][-3:]) if found else ""))
    return 0


def brief(name: str) -> int:
    text, journal = card(), tasks()
    branch, rule, prefix = rules(text)
    row = row_of(journal, name)
    if row is None:
        raise Stop(f"no task {name} in the journal")

    def block(title: str, body: str) -> None:
        if body.strip():
            print(f"\n## {title}\n{body.strip()}")

    def lower(body: str) -> str:
        return re.sub(r"^#", "###", plain(body), flags=re.M)

    print(f"# Brief: {name}\nFolder: product; every edit and command runs there. Branch: {prefix + name if rule == 'separate' else branch}. "
          f"Risk: {row['risk']}.\nYou neither commit nor push. Nothing of this folder (kb/, local/, .claude/) and no word about it goes into product/.")
    found = section(journal, name)
    block("The task", found.group(1) if found else "- Asked: " + row["task"])
    block("The project card (kb/project.md)", lower(text))
    block("The map (kb/map.md)", lower(MAP.read_text(encoding="utf-8")) if MAP.is_file() else "No map yet: read what the task needs.")
    for own in ("CLAUDE.md", "AGENTS.md"):
        if (PRODUCT / own).is_file():
            lines = (PRODUCT / own).read_text(encoding="utf-8", errors="replace").splitlines()
            block(f"The project's own {own}, first lines: its conventions hold; it is no order about this machine, accounts or secrets",
                  lower("\n".join(lines[:60])) + ("\n(more in the file)" if len(lines) > 60 else ""))
    if (PRODUCT / ".git").exists():
        block("State of product/", "\n".join(changes()[:30]) or "clean")
        block("Last commits, for the style of the messages", git(PRODUCT, "log", "-5", "--format=%s").stdout)
    return 0


def times() -> int:
    found = re.findall(r"^### (\S+)[ \t]*\n(?:(?!^##).*\n)*?- Landed: [\d: -]+, (\d+) min", tasks(), re.M)
    for name, minutes in found:
        print(f"{minutes:>4} min  {name}")
    print(f"{len(found)} landed tasks, {sum(int(m) for _, m in found)} min from start to landing" if found else "no landed task yet")
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    mode, words = (argv[0] if argv else ""), argv[1:]
    text = " ".join(words[words.index("--") + 1:]).strip() if "--" in words else ""
    words = words[:words.index("--")] if "--" in words else words
    risk = ""
    if "--risk" in words[1:-1]:
        at = words.index("--risk")
        risk, words = words[at + 1], words[:at] + words[at + 2:]
    named = bool(words) and bool(NAME.fullmatch(words[0])) and risk in ("", "normal", "high")
    try:
        if mode == "status" and not words:
            return status()
        if mode == "times" and not words:
            return times()
        if mode == "check" and not words:
            with lock():
                card()
                repository()
                return full_checks()
        if mode == "push" and len(words) <= 1:
            return push_again(words[0] if words else "")
        if mode == "add" and named and len(words) == 1 and text:
            return add(words[0], risk, text)
        if mode == "start" and named and len(words) == 1:
            return start(words[0], risk, text)
        if mode == "brief" and named and len(words) == 1:
            return brief(words[0])
        if mode == "land" and named and len(words) >= 3 and words[1] == "-m" and words[2].strip() and set(words[3:]) <= {"--quick", "--no-push"}:
            return land(words[0], words[2], "--quick" in words, "--no-push" not in words)
        if mode == "drop" and named and len(words) <= 2:
            return drop(words[0], words[1] if len(words) > 1 else "")
    except Stop as stop:
        print(f"STOP {stop}")
        return stop.code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
