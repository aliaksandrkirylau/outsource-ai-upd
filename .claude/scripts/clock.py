#!/usr/bin/env python3
"""Clock of the steps of a task: what took how long.

  sh .claude/scripts/py.sh .claude/scripts/clock.py start "<task> <step>"   "PROJ-012 coder round 1"
  sh .claude/scripts/py.sh .claude/scripts/clock.py stop "<task> <step>"    prints the minutes
  sh .claude/scripts/py.sh .claude/scripts/clock.py show ["<task>"]         the finished steps, all or of one task

Kept in local/timings.tsv (this machine only): step, start, end, minutes. A step started again after a cut-off run
starts from zero.
"""
import sys
from datetime import datetime
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "local" / "timings.tsv"
FORM = "%Y-%m-%d %H:%M"


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    mode, name = (sys.argv[1:] + ["", ""])[:2]
    name = " ".join(name.split())
    if mode not in ("start", "stop", "show") or (mode != "show" and not name):
        print(__doc__)
        return 2
    lines = FILE.read_text(encoding="utf-8").splitlines() if FILE.is_file() else []
    rows = [row for row in (line.split("\t") for line in lines) if len(row) == 4]
    if mode == "show":
        chosen = [row for row in rows if row[3] and (not name or row[0] == name or row[0].startswith(name + " "))]
        for step, start, _, minutes in chosen:
            print(f"{minutes:>4} min  {start}  {step}")
        print(f"{sum(int(row[3]) for row in chosen)} min in {len(chosen)} steps; steps at the same time are counted twice")
        return 0
    now = datetime.now().strftime(FORM)
    running = [row for row in rows if row[0] == name and not row[3]]
    if mode == "start":
        rows = [row for row in rows if row not in running] + [[name, now, "", ""]]
        print(f"started: {name}")
    elif not running:
        print(f"the clock of {name!r} is not running")
        return 1
    else:
        minutes = round((datetime.strptime(now, FORM) - datetime.strptime(running[-1][1], FORM)).total_seconds() / 60)
        running[-1][2:] = [now, str(minutes)]
        print(f"{name}: {minutes} min")
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_bytes(("\n".join("\t".join(row) for row in rows) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
