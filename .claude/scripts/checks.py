#!/usr/bin/env python3
"""Receipts for test runs: a green run is not repeated while the code is the same.

  sh .claude/scripts/py.sh .claude/scripts/checks.py run --kind full|fast [--dir product] [--budget SECONDS] [--limit SECONDS] [--force] -- <command>
  sh .claude/scripts/py.sh .claude/scripts/checks.py status [--dir product]
  sh .claude/scripts/py.sh .claude/scripts/checks.py limit SECONDS [--dir .] -- <command>

<command> is a command with its arguments, or one quoted shell string ('npm run lint && npm test'). It runs
through sh in --dir (a path from the working folder), without a terminal and without input.

The receipt (local/checks/*.json) holds the command, its result and a fingerprint of the repository at --dir:
the paths and contents of all tracked and all untracked, not ignored files as they are on disk. No commit hash:
a receipt stays valid when the same code is committed. `run` with a green receipt for the same code, folder,
kind and command prints `RECEIPT VALID: ...` and starts nothing. Otherwise it runs the command, writes the
receipt and leaves with the exit code of the command (2: wrong use of this script). A red run is recorded and
never reused; so is a run during which the code changed. Going over --budget prints a line and fails nothing;
going over --limit (1800) stops the run with everything it started.

`limit` runs any command that may hang (docker, a server, an installation) and writes no receipt. After SECONDS
the command and everything it started are killed, exit code 124. A process the command leaves in the background
goes on, and nobody waits for its output.

Limits. Not in the fingerprint, so a change there needs --force: ignored files (.env, build output), installed
packages, services and databases, environment variables, file modes. The exit code is all this script knows:
join commands with && (in `a; b` a failure of a is lost). In `a | b` a failure of a counts where sh knows
pipefail (Git Bash, macOS); a dash without it takes the result of b.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECEIPTS = ROOT / "local" / "checks"
INSIDE = ROOT / "local" / "inside"  # written by lane.py link: this setup stands inside the project, product/ is the folder around it
GIT_WRITE = re.compile(r"\bgit\b[^\n;|&]*\b(?:commit|push)\b", re.I)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07")
PIPEFAIL = "(set -o pipefail) 2>/dev/null && set -o pipefail\n"
TAIL_LINES, TAIL_BYTES = 15, 65536
TIMED_OUT = 124


class NoRepository(Exception):
    pass


def find_sh() -> str | None:
    """The POSIX shell; on Windows the one of Git, also when it is not on PATH. Imported by the other scripts."""
    found = shutil.which("sh")
    if found or os.name != "nt":
        return found
    try:
        core = subprocess.run(["git", "--exec-path"], capture_output=True, encoding="utf-8", errors="replace").stdout.strip()
    except OSError:
        return None
    # <Git>/mingw64/libexec/git-core: bin/sh.exe puts the tools of Git Bash on PATH, usr/bin/sh.exe does not
    paths = [Path(core).parents[2] / "bin" / "sh.exe"] if core and len(Path(core).parents) > 2 else []
    return next((str(p) for p in paths if p.is_file()), None)


def git(folder: Path, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    try:
        return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, env=env)
    except OSError as error:
        raise NoRepository(f"git does not start: {error}")


def digest(top: str, name: bytes) -> str | None:
    """sha256 of one file; None when it is gone from the disk."""
    path = os.path.abspath(os.path.join(top, os.fsdecode(name)))
    if os.name == "nt" and path[1:2] == ":":
        path = "\\\\?\\" + path  # paths longer than 260 characters
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            return hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
        if stat.S_ISDIR(mode):  # a submodule or a nested repository
            return fingerprint(Path(top, os.fsdecode(name)))[0] if os.path.exists(os.path.join(path, ".git")) else None
        total = hashlib.sha256()
        with open(path, "rb", buffering=0) as file:
            for block in iter(lambda: file.read(1 << 20), b""):
                total.update(block)
        return total.hexdigest()
    except FileNotFoundError:
        return None


def fingerprint(folder: Path) -> tuple[str, dict[bytes, str]]:
    """The fingerprint of the whole repository that holds `folder`, and the digest of each file."""
    found = git(folder, "rev-parse", "--show-toplevel")
    if found.returncode != 0:
        raise NoRepository("it is not a git repository")
    top = os.fsdecode(found.stdout).rstrip("\r\n")
    if git(folder, "check-ignore", "-q", ".").returncode == 0:  # product/ before its own `git init`
        raise NoRepository(f"the repository at {top} ignores this folder")
    listed = git(Path(top), "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed.returncode != 0:
        raise NoRepository("git ls-files failed: " + listed.stderr.decode("utf-8", "replace").strip()[:200])
    names = sorted(set(listed.stdout.split(b"\0")) - {b""})
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        files = {name: value for name, value in zip(names, pool.map(lambda n: digest(top, n), names)) if value}
    total = hashlib.sha256()
    for name, value in files.items():
        total.update(name + b"\0" + value.encode() + b"\n")
    return total.hexdigest(), files


def folder_name(folder: Path) -> str:
    return folder.relative_to(ROOT).as_posix() if folder == ROOT or ROOT in folder.parents else folder.as_posix()


def receipt_path(folder: Path, kind: str, command: str) -> Path:
    key = hashlib.sha256("\0".join((folder_name(folder), kind, command)).encode("utf-8", "surrogatepass")).hexdigest()
    return RECEIPTS / f"{kind}-{key[:16]}.json"


def read_receipt(path: Path) -> dict | None:
    try:
        receipt = json.loads(path.read_text(encoding="utf-8"))
        return receipt if isinstance(receipt, dict) else None
    except (OSError, ValueError):
        return None


def reason_not_valid(receipt: dict, code: str) -> str:
    """Why the receipt does not count for the code with this fingerprint; empty when it does."""
    if receipt.get("exit_code") != 0:
        return f"red, exit code {receipt.get('exit_code')}"
    if receipt.get("reusable") is not True:
        return "the code changed during the run"
    return "" if receipt.get("fingerprint") == code else "the code changed since"


def summary(receipt: dict) -> str:
    lines = receipt.get("output_tail") or ["(no output)"]
    when = str(receipt.get("started", ""))[:16].replace("T", " ")
    return f"{receipt.get('kind')} green at {when}, {receipt.get('seconds')} s, {lines[-1].strip()[:200]}"


def windows_job(process: subprocess.Popen):
    """A job object around the process: it also reaches the children that taskkill /T loses under Git Bash."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
    kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    job = kernel.CreateJobObjectW(None, None)
    joined = job and kernel.AssignProcessToJobObject(job, int(process._handle))
    return (lambda: kernel.TerminateJobObject(job, TIMED_OUT)) if joined else None


def kill_tree(process: subprocess.Popen, job) -> None:
    if os.name != "nt":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    elif job:
        job()
    else:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    process.wait()


def execute(shell: str, command: str, folder: Path, limit: float) -> tuple[int, list[str]]:
    """Run the command, pass its output on as it comes, return the exit code and the last lines."""
    process = subprocess.Popen([shell, "-c", PIPEFAIL + command], cwd=str(folder), stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
    job = windows_job(process) if os.name == "nt" else None
    tail = bytearray()

    def copy() -> None:
        while True:
            block = os.read(process.stdout.fileno(), 65536)
            if not block:
                return
            tail.extend(block)
            del tail[:-TAIL_BYTES]
            try:
                sys.stdout.buffer.write(block)
                sys.stdout.buffer.flush()
            except OSError:
                pass  # nobody reads the output any more: the run and its receipt still count

    reader = threading.Thread(target=copy, daemon=True)
    reader.start()
    try:
        code = process.wait(limit)
    except subprocess.TimeoutExpired:
        kill_tree(process, job)
        code = TIMED_OUT
    reader.join(3)  # a process left in the background may keep the output open for ever
    if code == TIMED_OUT:
        print(f"TIME LIMIT: stopped after {limit:g} s with everything it started. Find out what it waited for "
              "before you run it again.", flush=True)
    text = ANSI.sub("", bytes(tail).decode("utf-8", "replace"))
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    return (code if code >= 0 else 128 - code), lines[-TAIL_LINES:]


def write_receipt(path: Path, receipt: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(f".{os.getpid()}.tmp")
    draft.write_bytes((json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8", "replace"))
    os.replace(draft, path)


def prepare(words: list[str]) -> tuple[str, str] | None:
    """The shell and the command line; None when it must not or cannot run here."""
    command = words[0] if len(words) == 1 else " ".join(shlex.quote(word) for word in words)
    if GIT_WRITE.search(command):
        print("checks: refused, the command names git commit or git push. The commit check does not see them in here: "
              "run them on their own.", file=sys.stderr)
        return None
    shell = find_sh()
    if not shell:
        print("checks: no sh found. On Windows install Git for Windows.", file=sys.stderr)
        return None
    return shell, command


def run(options: argparse.Namespace, words: list[str], folder: Path) -> int:
    ready = prepare(words)
    if not ready:
        return 2
    shell, command = ready
    path, before, problem = receipt_path(folder, options.kind, command), None, ""
    try:
        before = fingerprint(folder)
    except (NoRepository, OSError) as error:
        problem = str(error)
        print(f"NO RECEIPT: {folder_name(folder)}: {problem}. The command runs, and nothing is recorded.", flush=True)
    if before and not options.force:
        receipt = read_receipt(path)
        if receipt and not reason_not_valid(receipt, before[0]):
            print("RECEIPT VALID: " + summary(receipt))
            return 0
    path.unlink(missing_ok=True)  # an interrupted run must not leave the older result behind
    started, clock = datetime.now().astimezone(), time.monotonic()
    code, lines = execute(shell, command, folder, options.limit)
    seconds = round(time.monotonic() - clock, 1)
    if before:
        try:
            after = fingerprint(folder)[1]
            changed = sorted(n for n in before[1].keys() | after.keys() if before[1].get(n) != after.get(n))
        except (NoRepository, OSError) as error:
            changed = [str(error).encode("utf-8", "replace")]
        write_receipt(path, {
            "command": command, "dir": folder_name(folder), "kind": options.kind, "exit_code": code,
            "started": started.isoformat(timespec="seconds"), "seconds": seconds, "fingerprint": before[0],
            "reusable": code == 0 and not changed, "output_tail": lines})
        state = "green" if code == 0 else f"red, exit code {code}"
        print(f"RECEIPT WRITTEN: {options.kind} {state}, {seconds} s, {path.relative_to(ROOT).as_posix()}")
        if changed:
            names = ", ".join(n.decode("utf-8", "replace") for n in changed[:5]) + (" ..." if len(changed) > 5 else "")
            print(f"NOT REUSABLE: the code changed during the run ({len(changed)}): {names}")
    if options.budget is not None and seconds > options.budget:
        print(f"OVER BUDGET: {options.kind} took {seconds} s, the budget is {options.budget:g} s")
    return code


def status(folder: Path) -> int:
    try:
        code = fingerprint(folder)[0]
    except (NoRepository, OSError) as error:
        print(f"checks: no receipts for {folder_name(folder)}: {error}")
        return 0
    receipts = [r for r in map(read_receipt, sorted(RECEIPTS.glob("*.json"))) if r and r.get("dir") == folder_name(folder)]
    for receipt in receipts:
        why = reason_not_valid(receipt, code)
        if why:
            print(f"not valid: {receipt.get('kind')} ({why}) | {receipt.get('command')}")
        else:
            print(f"VALID: {summary(receipt)} | {receipt.get('command')}")
    if not receipts:
        print(f"checks: no receipts for {folder_name(folder)}")
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    parser = argparse.ArgumentParser(prog="checks.py", description="Receipts for test runs; details: the head of this file.")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("run", "status"):
        action = actions.add_parser(name)
        action.add_argument("--dir", default="product", help="folder of the code, from the working folder")
        if name == "run":
            action.usage = "checks.py run --kind full|fast [--dir product] [--budget SECONDS] [--limit SECONDS] [--force] -- <command>"
            action.add_argument("--kind", choices=("full", "fast"), required=True)
            action.add_argument("--budget", type=float, metavar="SECONDS")
            action.add_argument("--limit", type=float, default=1800, metavar="SECONDS")
            action.add_argument("--force", action="store_true", help="run even when a valid receipt exists")
    action = actions.add_parser("limit")
    action.usage = "checks.py limit SECONDS [--dir .] -- <command>"
    action.add_argument("seconds", type=float)
    action.add_argument("--dir", default=".", help="folder to run in, from the working folder")
    at = argv.index("--") if "--" in argv else len(argv)
    options, words = parser.parse_args(argv[:at]), argv[at + 1:]
    folder = ROOT.parent if INSIDE.is_file() and options.dir.strip("/\\") == "product" else (ROOT / options.dir).resolve()
    if not folder.is_dir():
        parser.error(f"--dir {options.dir}: no such folder")
    if options.action == "status":
        return status(folder)
    if not any(word.strip() for word in words):
        parser.error("no command after --")
    if options.action == "limit":
        ready = prepare(words)
        return execute(*ready, folder, options.seconds)[0] if ready else 2
    return run(options, words, folder)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
