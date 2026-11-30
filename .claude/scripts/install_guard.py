#!/usr/bin/env python3
"""Put a new guard in place without ever leaving a broken one behind.

The guard reads every tool call of every session and blocks when it fails. A guard with an error
would therefore block the very tools that could repair it. So a change is never made in
`.claude/hooks/guard.py` itself: it is made in a copy somewhere else, and this script

  1. compiles the copy;
  2. runs the whole test table against it (`.claude/hooks/test_guard.py --guard <copy>`), with the
     Python found first on the path and with the system Python;
  3. keeps the running guard as `local/guard.last-good.py`;
  4. moves the copy into place in one step.

If a step fails, nothing is changed.

Usage: python3 -I .claude/scripts/install_guard.py <path of the new guard>

Recovery by hand, when a session is blocked by a broken guard (run in a terminal):
  cp {{WORKING_FOLDER}}/local/guard.last-good.py {{WORKING_FOLDER}}/.claude/hooks/guard.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / ".claude" / "hooks" / "guard.py"
TESTS = ROOT / ".claude" / "hooks" / "test_guard.py"
LAST_GOOD = ROOT / "local" / "guard.last-good.py"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    candidate = Path(sys.argv[1]).expanduser().resolve()
    if not candidate.is_file():
        print(f"not a file: {candidate}")
        return 2
    try:
        compile(candidate.read_text(), str(candidate), "exec")
    except SyntaxError as error:
        print(f"the new guard does not compile, nothing changed:\n{error}")
        return 1
    interpreters = [sys.executable]
    if Path("/usr/bin/python3").is_file() and os.path.realpath("/usr/bin/python3") != os.path.realpath(sys.executable):
        interpreters.append("/usr/bin/python3")
    for python in interpreters:
        run = subprocess.run([python, "-I", str(TESTS), "--guard", str(candidate)], capture_output=True, text=True, check=False)
        summary = (run.stdout.strip().split("\n") or [""])[-1]
        print(f"{python}: {summary}")
        if run.returncode != 0:
            print("\n".join(run.stdout.strip().split("\n")[-25:]))
            print(run.stderr.strip()[-2000:])
            print("the test table does not pass with the new guard, nothing changed")
            return 1
    LAST_GOOD.parent.mkdir(exist_ok=True)
    if GUARD.is_file():
        shutil.copy2(GUARD, LAST_GOOD)
    staging = GUARD.with_name("guard.py.new")
    shutil.copyfile(candidate, staging)
    os.replace(staging, GUARD)
    print(f"installed: {GUARD} ({len(GUARD.read_text().splitlines())} lines); the guard before it: {LAST_GOOD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
