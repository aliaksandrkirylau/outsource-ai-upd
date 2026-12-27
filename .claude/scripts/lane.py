#!/usr/bin/env python3
"""The routine around the tasks of a personal project, one call per step. Every coder works in a lane: a git worktree
of product/ under local/work/<name> on the local branch work-<name>. product/ itself only receives finished lanes.

  L="sh .claude/scripts/py.sh .claude/scripts/lane.py"
  $L status                     what is half done: the plan, the lanes, the check folders, commits not pushed
  $L brief T-03 | ship | wave 2 everything an agent needs to begin: values, answers, boundaries, its task, a map of the code
  $L open                       a lane for every task that can start now; sets in-progress and starts the clock
  $L open ship | fix-2 | T-03   one lane by name: ship (deploy files and README), fix-N (points of wave check N), a lost one
  $L land T-03 -m "<message>"   receipt, commit, on top of main, into product/, cleanup, done, clock. No push
  $L land T-03 -m "..." --blocked   the same for the part that works; the task becomes blocked
  $L close [-- "<full checks>"] full checks once on product/, push to origin main, a complete wave gets its check folder
  $L verdict 2 ok|returned|known    the result of wave check 2; ok and known remove its folder
  $L verdict 2 pending          an interrupted wave check starts again: its folder is made again
  $L drop T-03 | ship | wave 2  remove a lane without landing it (a task goes back to todo), or a check folder

Exit codes: 0 done; 1 refused, with the reason; 3 conflict (the lane holds main with conflict marks: the same coder
resolves them and the lane is landed again); 4 pushed nothing (the commits stay local); 5 the commit check said no;
6 busy (another call works on product/: repeat in a moment).

The commit check hook sees only git commit and git push typed as commands, never one inside a script. So this script
asks commit_check.py itself, with the very command line it is about to run, before every commit and push, and stops
when the answer is anything but a pass. It never forces, never skips hooks, never touches the identity or a remote,
and pushes nothing but main of product/ to origin. Lane branches are local and deleted after landing.

The full checks and the install command are the rows `Full checks` and `Install` of product/CLAUDE.md, section
Commands. `close` runs them through checks.py: a green receipt for the same code is reused, 60 seconds are the budget,
300 the hard limit. Landing waits while `close` runs; give `close` a timeout of 330 seconds.
"""
from __future__ import annotations

import contextlib
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / ".claude" / "scripts"), str(ROOT / ".claude" / "hooks")]
import checks  # noqa: E402
import commit_check  # noqa: E402
import plan  # noqa: E402

PRODUCT, WORK, CHECK, LOCK = ROOT / "product", ROOT / "local" / "work", ROOT / "local" / "check", ROOT / "local" / "lane.lock"
TASK, FREE, FIX = re.compile(r"T-\d+"), re.compile(r"[a-z][a-z0-9-]*"), re.compile(r"fix-(\d+)")
BUDGET, LIMIT = 60, 300  # seconds for the full checks: over the first is a finding, at the second they are stopped
MARKS = r"^(<<<<<<<|>>>>>>>) "


class Stop(Exception):
    def __init__(self, text: str, code: int = 1):
        super().__init__(text)
        self.code = code


def rel(folder: Path) -> str:
    return folder.relative_to(ROOT).as_posix()


def git(folder: Path, *args: str, **more) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, encoding="utf-8", errors="replace", **more)


def out(folder: Path, *args: str) -> str:
    done = git(folder, *args)
    if done.returncode != 0:
        raise Stop(f"git {' '.join(args[:2])} failed in {rel(folder)}: {(done.stderr or done.stdout).strip()[:400]}")
    return done.stdout.strip()


def read_plan() -> str:
    if not plan.PLAN.is_file():
        raise Stop("no kb/plan.md yet: start with /build <spec> <repository link>")
    return plan.PLAN.read_text(encoding="utf-8")


def write_plan(text: str) -> None:
    plan.PLAN.write_bytes(text.encode("utf-8"))


def changed(text: str, *words: str) -> str:
    try:
        return plan.change(text, list(words))
    except ValueError as error:
        raise Stop(str(error))


@contextlib.contextmanager
def lock(wait: float = float(os.environ.get("LANE_WAIT", "20"))):
    """One call at a time changes product/ and the plan."""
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
                raise Stop("busy: another lane.py call works on product/ (close runs the full checks). Repeat this call in a moment", 6)
            time.sleep(0.3)
    os.close(handle)
    try:
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            LOCK.unlink()


def allowed(folder: Path, *args: str) -> None:
    """Ask the commit check about the git call this script is about to make; stop unless it passes."""
    command = " ".join(shlex.quote(word) for word in ("git", "-C", folder.as_posix(), *args))
    try:
        verdict = commit_check.check({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(ROOT)})
    except Exception as error:  # fail closed, like the hook
        raise Stop(f"the commit check failed ({type(error).__name__}: {error}). Nothing is committed or pushed", 5)
    if verdict:
        raise Stop(f"{verdict[1]} Nothing is committed or pushed: fix the cause, then the same call again", 5)


def unborn() -> bool:
    return git(PRODUCT, "rev-parse", "-q", "--verify", "HEAD").returncode != 0


def place(name: str) -> Path:
    """The folder of a lane: its worktree, or product/ itself for the first task of an empty repository."""
    return WORK / name if (WORK / name).is_dir() else PRODUCT


def port(name: str) -> int:
    return 8100 + int(name[2:]) % 90 if TASK.fullmatch(name) else 8190 + sum(name.encode()) % 9


def rebasing(folder: Path) -> bool:
    return any((folder / out(folder, "rev-parse", "--git-path", state)).exists() for state in ("rebase-merge", "rebase-apply"))


def remove(folder: Path, branch: str = "") -> None:
    """Remove a worktree this script made under local/, and its local branch."""
    if folder.is_dir() and ROOT / "local" in folder.parents:
        if git(PRODUCT, "worktree", "remove", "--force", str(folder)).returncode != 0:
            shutil.rmtree(str(folder), ignore_errors=True)
        if folder.exists():
            print(f"NOTE {rel(folder)} could not be removed, a program still holds a file in it: stop it, then remove the folder")
    git(PRODUCT, "worktree", "prune")
    if branch:
        git(PRODUCT, "branch", "-D", branch)


def command_of(label: str) -> str:
    """The command of a row of product/CLAUDE.md, section Commands, whose description starts with the label."""
    try:
        text = (PRODUCT / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    found = re.search(rf"^\|\s*`([^`\n]+)`\s*\|\s*{label}\b", text, re.M | re.I)
    return found.group(1).replace("\\|", "|").strip() if found and "<" not in found.group(1) else ""


def receipt(folder: Path, kind: str = "", command: str = "") -> bool:
    """True when a green receipt holds for the code in the folder as it is now."""
    try:
        code = checks.fingerprint(folder)[0]
    except (checks.NoRepository, OSError):
        return False
    found = [checks.read_receipt(checks.receipt_path(folder, kind, command))] if command else \
        [r for r in map(checks.read_receipt, checks.RECEIPTS.glob("*.json")) if r and r.get("dir") == checks.folder_name(folder)]
    return any(r and not checks.reason_not_valid(r, code) for r in found)


def script(*args: str, limit: float) -> subprocess.CompletedProcess:
    """Run checks.py with the Python that runs this script."""
    call = [sys.executable, "-X", "utf8", "-I", "-B", str(ROOT / ".claude" / "scripts" / "checks.py"), *args]
    try:
        return subprocess.run(call, cwd=str(ROOT), capture_output=True, encoding="utf-8", errors="replace", timeout=limit + 60)
    except subprocess.TimeoutExpired:  # checks.py stops the command itself; this is the net below it
        return subprocess.CompletedProcess(call, checks.TIMED_OUT, f"TIME LIMIT: no end after {limit + 60:g} s", "")


# ---------------------------------------------------------------- open

def make(text: str, name: str) -> str:
    """Make the lane and write its start into the plan; return the new text."""
    row = next((r for r in plan.tasks(text) if r["id"] == name), None)
    if TASK.fullmatch(name):
        if row is None or row["status"] not in ("todo", "in-progress"):
            raise Stop(f"{name}: no task with that ID is todo or in progress")
        text = changed(text, "set", name, "in-progress")
    elif FREE.fullmatch(name) and name != "wave":
        text = plan.clock(text, name, stop=False)
    else:
        raise Stop(f"{name!r} is no lane name: a task ID, ship, fix-N or another short lower-case word")
    folder, branch = PRODUCT, "work-" + name
    if not unborn():
        folder = WORK / name
        if not folder.is_dir():
            WORK.mkdir(parents=True, exist_ok=True)
            kept = git(PRODUCT, "rev-parse", "-q", "--verify", "refs/heads/" + branch).returncode == 0
            out(PRODUCT, "worktree", "add", *((str(folder), branch) if kept else ("-b", branch, str(folder), "main")))
    write_plan(text)
    depth = plan.depths(plan.tasks(text)).get(name, 0)
    strong = row and (row["risk"] == "high" or depth == 1) or FIX.fullmatch(name)
    print(" | ".join(filter(None, [name, rel(folder), f"port {port(name)}", row and f"risk {row['risk']}",
                                   "model opus" if strong else "", row and row["task"]])))
    return text


def open_lanes(names: list[str]) -> int:
    with lock():
        text = read_plan()
        if not (PRODUCT / ".git").exists():
            raise Stop("product/ is no repository yet: the build skill, section Repository, first")
        opened = len(names)
        for name in names:
            text = make(text, name)
        while not names and plan.startable(text, plan.tasks(text)):
            text, opened = make(text, plan.startable(text, plan.tasks(text))[0]["id"]), opened + 1
        if not opened:
            print("nothing can start now")
            print("\n".join(plan.show(text, plan.tasks(text))))
            return 0
    print("One coder per line, all in one message. Each begins with: sh .claude/scripts/py.sh .claude/scripts/lane.py brief <name>")
    return 0


# ---------------------------------------------------------------- land

def land(name: str, message: str, blocked: bool) -> int:
    with lock():
        text = read_plan()
        folder, branch, is_task = place(name), "work-" + name, bool(TASK.fullmatch(name))
        if is_task and not any(r["id"] == name and r["status"] == "in-progress" for r in plan.tasks(text)):
            raise Stop(f"{name} is not in progress")
        if name != "ship" and not receipt(folder):
            raise Stop(f"no green receipt for the code in {rel(folder)} as it is now. The coder runs the tests of its module once more: "
                       f"sh .claude/scripts/py.sh .claude/scripts/checks.py run --kind fast --budget 20 --limit 120 --dir {rel(folder)} -- \"<command>\"")
        resolving = rebasing(folder)
        out(folder, "add", "-A")
        marked = git(folder, "grep", "--cached", "-I", "-l", "-E", MARKS).stdout.split() if resolving else []
        if marked:
            raise Stop("conflict marks are left in: " + ", ".join(marked))
        staged = git(folder, "diff", "--cached", "--quiet").returncode != 0
        ahead = folder != PRODUCT and out(folder, "rev-list", "--count", "main..HEAD") != "0"
        if not (staged or ahead or resolving):
            raise Stop(f"nothing to land: {rel(folder)} holds no change")
        if staged or resolving:
            allowed(folder, "commit", "-m", message)
            done = git(folder, "rebase", "--continue", env=dict(os.environ, GIT_EDITOR="true")) if resolving else \
                git(folder, "commit", "-q", "-m", message)
            if done.returncode != 0:
                raise Stop(f"the commit failed in {rel(folder)}: {(done.stderr or done.stdout).strip()[:400]}")
        if folder != PRODUCT:
            if out(PRODUCT, "symbolic-ref", "--short", "HEAD") != "main":
                raise Stop("product/ is not on main: nothing is brought into another branch")
            moved = git(folder, "rebase", "main")
            if moved.returncode != 0:
                files = out(folder, "diff", "--name-only", "--diff-filter=U").split()
                if not files:
                    raise Stop(f"{rel(folder)} cannot be put on top of main: {(moved.stderr or moved.stdout).strip()[:400]}")
                raise Stop(f"CONFLICT {name}: main changed the same lines in: {', '.join(files)}. {rel(folder)} now holds main with conflict "
                           "marks in these files; product/ and the other lanes are untouched. The same coder resolves the marks and runs "
                           "its tests, then the same land call again", 3)
            out(PRODUCT, "merge", "--ff-only", "-q", branch)
        commit = out(PRODUCT, "rev-parse", "HEAD")
        if is_task:
            text = changed(text, "set", name, "blocked") if blocked else changed(text, "set", name, "done", commit)
        else:
            with contextlib.suppress(ValueError):
                text = plan.clock(text, name, stop=True)
        again = FIX.fullmatch(name)
        wave = again and next((w for w in plan.waves(text) if w["n"] == int(again.group(1))), None)
        if wave:  # the same checker looks at the changed lines, in its folder moved to the new commit
            folder_of_check, before = CHECK / f"wave-{wave['n']}", wave["span"].split("..")[-1]
            remove(folder_of_check)
            out(PRODUCT, "worktree", "add", "--detach", str(folder_of_check), commit)
            text = plan.set_wave(text, wave["n"], "pending", f"{before}..{commit[:10]}")
        write_plan(text)
        if folder != PRODUCT:
            remove(folder, branch)
    print(f"LANDED {name}: {commit[:10]} on main of product/, not pushed yet" + (", the task is blocked" if blocked else ""))
    if wave:
        print(f"Same checker: wave check {wave['n']}, later round. Folder: {rel(folder_of_check)}. Changed since {before}.")
    print("\n".join(plan.show(text, plan.tasks(text))))
    return 0


# ---------------------------------------------------------------- close

def close(command: str) -> int:
    with lock():
        text = read_plan()
        if unborn():
            raise Stop("product/ has no commit yet: nothing to close")
        command = command or command_of("Full checks")
        if not command:
            raise Stop("no full checks: product/CLAUDE.md, section Commands, has no row `Full checks`. Name the command after --")
        if not receipt(PRODUCT, "full", command):
            install = command_of("Install")
            done = script("limit", "120", "--dir", "product", "--", install, limit=120) if install else None
            if done and done.returncode != 0:
                print("\n".join(done.stdout.splitlines()[-15:]))
                raise Stop(f"the install command failed in product/ (exit code {done.returncode}): {install}")
        done = script("run", "--kind", "full", "--budget", str(BUDGET), "--limit", str(LIMIT), "--dir", "product", "--", command, limit=LIMIT)
        print("\n".join(done.stdout.splitlines()[-(12 if done.returncode == 0 else 40):]))
        if done.returncode != 0:
            raise Stop(f"RED: the full checks fail on the merged code (exit code {done.returncode}). Nothing is pushed, no wave is closed. "
                       "One coder in a lane of its own (lane.py open fix-<wave>), then close again")
        head, pushed = out(PRODUCT, "rev-parse", "HEAD"), ""
        if "origin" not in out(PRODUCT, "remote").split() or (plan.field(text, "Repository") or "").startswith("local"):
            pushed = "local only"
        elif out(PRODUCT, "symbolic-ref", "--short", "HEAD") != "main":
            raise Stop("product/ is not on main: nothing is pushed")
        else:
            allowed(PRODUCT, "push", "-u", "origin", "main")
            try:
                push = git(PRODUCT, "push", "-u", "origin", "main", env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), timeout=120)
                problem = "" if push.returncode == 0 else (push.stderr or push.stdout).strip()[-400:]
            except subprocess.TimeoutExpired:
                problem = "no answer in 120 seconds"
            pushed = "pushed to origin main" if not problem else ""
            if problem:
                print(f"PUSH FAILED: {problem}\nThe commits stay local. The remote moved ahead: build skill, section Close. "
                      "No access: go on, the next close tries again")
        names = plan.due(text, plan.tasks(text))
        if names:
            before = (plan.waves(text) or [{"span": "-"}])[-1]["span"].split("..")[-1]
            text, number = plan.add_wave(text, f"{before}..{head[:10]}", names)
            folder = CHECK / f"wave-{number}"
            remove(folder)
            CHECK.mkdir(parents=True, exist_ok=True)
            out(PRODUCT, "worktree", "add", "--detach", str(folder), head)
            text = plan.clock(text, f"check wave {number}", stop=False)
            write_plan(text)
    rows = plan.tasks(text)
    print(f"CLOSED at {head[:10]}: full checks green, {pushed or 'NOT pushed'}")
    if names:
        last = not any(r["status"] in ("todo", "in-progress") for r in rows)
        note = "the only check to wait for: nothing else starts before its verdict" if number == 1 else \
            "the last wave: Phase 3, beside the walk-through" if last else "beside the next wave, nobody waits for it"
        print(f"WAVE {number}: {', '.join(names)}. Launch checker: wave check {number}. Folder: {rel(folder)}. ({note})")
    print("\n".join(plan.show(text, rows)))
    return 0 if pushed else 4


def verdict(number: str, word: str) -> int:
    with lock():
        text, folder = changed(read_plan(), "verdict", number, word), CHECK / f"wave-{number}"
        if word in ("ok", "known"):
            remove(folder)
        elif word == "pending" and not folder.is_dir():  # an interrupted check starts again
            CHECK.mkdir(parents=True, exist_ok=True)
            out(PRODUCT, "worktree", "add", "--detach", str(folder), plan.waves(text)[int(number) - 1]["span"].split("..")[-1])
        write_plan(text)
    print("\n".join(plan.show(text, plan.tasks(text))))
    return 0


def drop(words: list[str]) -> int:
    with lock():
        if words[0] == "wave" and len(words) > 1:
            remove(CHECK / f"wave-{words[1]}")
            return 0
        name, text = words[0], read_plan()
        if not (TASK.fullmatch(name) or FREE.fullmatch(name)):
            raise Stop(f"{name!r} is no lane name")
        remove(WORK / name, "work-" + name)
        if TASK.fullmatch(name):
            text = changed(text, "set", name, "todo")
        else:
            with contextlib.suppress(ValueError):
                text = plan.clock(text, name, stop=True)
        write_plan(text)
    print(f"dropped {name}: its folder and branch are gone" + (", the task is todo again" if TASK.fullmatch(name) else ""))
    return 0


# ---------------------------------------------------------------- status and brief

def status() -> int:
    text = read_plan()
    rows = plan.tasks(text)
    print("\n".join(plan.show(text, rows)))
    if not (PRODUCT / ".git").exists():
        print("product/: no repository yet")
        return 0
    lanes = sorted(p for p in WORK.iterdir() if p.is_dir()) if WORK.is_dir() else []
    for folder in lanes:
        files = len(out(folder, "status", "--porcelain").splitlines())
        state = "a conflict is being resolved there" if rebasing(folder) else f"{files} changed files, not committed" if files else \
            "committed, waits for land" if out(folder, "rev-list", "--count", "main..HEAD") != "0" else "no change yet"
        print(f"lane {folder.name}: {rel(folder)}, {state}")
    for row in rows:
        if row.get("status") == "in-progress" and WORK / row["id"] not in lanes:
            print(f"lane {row['id']}: " + ("works in product/ itself" if unborn() or out(PRODUCT, "status", "--porcelain")
                                           else f"no folder: lane.py open {row['id']} makes it again"))
    for folder in sorted(p for p in CHECK.iterdir() if p.is_dir()) if CHECK.is_dir() else []:
        print(f"check folder: {rel(folder)}")
    if not unborn():
        dirty = len(out(PRODUCT, "status", "--porcelain").splitlines())
        behind = git(PRODUCT, "rev-list", "--count", "origin/main..HEAD")
        print(f"product/: {out(PRODUCT, 'rev-parse', '--short', 'HEAD')} on {out(PRODUCT, 'rev-parse', '--abbrev-ref', 'HEAD')}, "
              f"{dirty} changed files, " + (f"{behind.stdout.strip()} commits not pushed" if behind.returncode == 0 else "nothing pushed yet"))
    return 0


def code_map(folder: Path, own: set[str]) -> list[str]:
    files = git(folder, "ls-files").stdout.splitlines()
    if len(files) <= 60:
        return files or ["(no tracked file yet)"]
    groups: dict[str, int] = {}
    for name in files:
        key = "/".join(name.split("/")[:2]) + "/" if name.count("/") > 1 else name.rsplit("/", 1)[0] + "/" if "/" in name else name
        groups[key] = groups.get(key, 0) + 1
    lines = [f"{key} ({count} files)" if key.endswith("/") else key for key, count in sorted(groups.items())]
    mine = [name for name in files if any(name == path or name.startswith(path + "/") for path in own)][:40]
    return lines + (["", "Of your Touches, there already:"] + mine if mine else [])


def brief(words: list[str]) -> int:
    text = read_plan()
    rows, name = plan.tasks(text), words[0]
    depth = plan.depths(rows)

    def block(title: str, body: str) -> None:
        if body.strip():
            print(f"\n## {title}\n{body.strip()}")

    def task(row: dict) -> None:
        print(f"\n### {row['id']} {row['task']} (risk {row['risk']}, depends on: {row['needs'] or 'nothing'})\n"
              + (plan.section(text, row["id"]) or "").strip())

    if name == "wave" and len(words) > 1:
        wave = next((w for w in plan.waves(text) if str(w["n"]) == words[1]), None)
        if wave is None:
            raise Stop(f"no wave {words[1]} under Waves: lane.py close writes it")
        folder, first = CHECK / f"wave-{wave['n']}", wave["span"].startswith("-")
        print(f"# Wave check {wave['n']}: {', '.join(wave['tasks'])}\nFolder: {rel(folder)}, a copy at the commit to check. "
              f"Port: {8200 + wave['n']}. Changed: {'everything in the folder' if first else 'git -C ' + rel(folder) + ' diff ' + wave['span']}. "
              "The full checks were green on this very code.")
        for title in ("Answers", "Assumptions", "Boundaries"):
            block(title, plan.part(text, title))
        for row in rows:
            if row["id"] in wave["tasks"]:
                task(row)
        if not first:
            block("Changed files", "\n".join(git(folder, "diff", "--stat", wave["span"]).stdout.splitlines()[-40:]))
        return 0
    row = next((r for r in rows if r["id"] == name), None)
    if row is None and not FREE.fullmatch(name):
        raise Stop(f"no task {name} in the table")
    folder = place(name)
    beside = [f"{r['id']} ({', '.join(sorted(plan.touches(text, r['id']) or ['?']))})" for r in rows
              if r.get("status") == "in-progress" and r["id"] != name]
    print(f"# Brief: {name}" + (f" {row['task']}" if row else "") + f"\nFolder: {rel(folder)}; every edit and command runs there. "
          f"Port: {port(name)}." + (f" Risk: {row['risk']}. Wave {depth[name]} of {max(depth.values())}." if row else "")
          + (f"\nBeside you, in folders of their own; their files are not yours: {'; '.join(beside)}." if beside else ""))
    block("Project", plan.part(text, "Project"))
    block("Answers", plan.part(text, "Answers"))
    block("Assumptions", "\n".join(line for line in plan.part(text, "Assumptions").split("\n")
                                   if not row or name in line or not TASK.search(line)))
    if name == "ship":
        block("Deploy", plan.part(text, "Deploy"))
    if not row:
        block("Findings", plan.part(text, "Findings"))
    block("Boundaries", plan.part(text, "Boundaries"))
    if row:
        task(row)
    try:
        rules = re.sub(r"<!--.*?-->", "", (folder / "CLAUDE.md").read_text(encoding="utf-8", errors="replace"), flags=re.S)
        block("CLAUDE.md of the product", re.sub(r"^#", "###", rules, flags=re.M))
    except OSError:
        block("CLAUDE.md of the product", "Not there yet: the first task makes it from guide/product-CLAUDE.template.md.")
    block("Code map", "\n".join(code_map(folder, plan.touches(text, name) or set() if row else set())))
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    mode, words = (argv[0] if argv else ""), argv[1:]
    try:
        if mode == "status":
            return status()
        if mode == "open":
            return open_lanes(words)
        if mode == "brief" and words:
            return brief(words)
        if mode == "land" and len(words) >= 3 and words[1] == "-m" and words[2].strip() and set(words[3:]) <= {"--blocked"}:
            return land(words[0], words[2], "--blocked" in words)
        if mode == "close" and (not words or words[0] == "--" and len(words) == 2):
            return close(words[1] if words else "")
        if mode == "verdict" and len(words) == 2:
            return verdict(*words)
        if mode == "drop" and words:
            return drop(words)
    except Stop as stop:
        print(f"STOP {stop}")
        return stop.code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
