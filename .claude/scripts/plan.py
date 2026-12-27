#!/usr/bin/env python3
"""State of kb/plan.md, the one state file of a personal project. The orchestrator changes it through this script.

  P="sh .claude/scripts/py.sh .claude/scripts/plan.py"
  $P status                        stage, counts, the tasks that can start now, open checks
  $P check                         errors of the plan; exit code 1 when there is one
  $P set T-01 in-progress|todo     the status of a task; in-progress starts its clock
  $P set T-01 done <commit>        a high task then waits for its check; also: set T-01 blocked
  $P verdict T-01 ok|returned      the result of the check of a high task
  $P start "<step>", stop "<step>" the clock of any other step ("check T-01", "walk-through")
  $P times                         minutes per step and in all

Checks: the stage, a Go date and the repository once the run is building, no open task or check in the last stages, no open
task behind a blocked one, known status and risk words, unique IDs, dependencies that exist and stand earlier in the table,
a section with criteria per task, a commit for every done task, at most two tasks in progress, and only when they
share no file under Touches.
"""
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "kb" / "plan.md"
STAGES = ("checkpoint", "building", "final", "finished")
STATUSES = ("todo", "in-progress", "done", "blocked")
RISKS = ("normal", "high")
TOGETHER = 2  # tasks in work at the same time
CLOCK = "%Y-%m-%d %H:%M"


def field(text, name):
    match = re.search(rf"^- {name}:[ \t]*(.*)$", text, re.M)
    return match.group(1).strip() if match else None


def tasks(text):
    rows = []
    for line in text.split("\n"):
        if re.match(r"\|[\s*`]*T-\d+[\s*`]*\|", line):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            cells[0] = cells[0].strip("*` ")
            rows.append(dict(zip(("id", "task", "risk", "needs", "status", "commit"), cells), cells=len(cells)))
    return rows


def section(text, task_id):
    match = re.search(rf"^### {task_id}\b.*?\n(.*?)(?=^##|\Z)", text, re.M | re.S)
    return match.group(1) if match else None


def touches(text, task_id):
    """The files and folders of a task, from the backticks of its Touches line; None when it names none."""
    names = re.findall(r"`([^`]+)`", field(section(text, task_id) or "", "Touches") or "")
    return {name.replace("\\", "/").rstrip("/*") for name in names} or None


def apart(text, one, other):
    """True when the two tasks name their files and share none. A folder holds everything below it."""
    first, second = touches(text, one), touches(text, other)
    if not first or not second:
        return False
    return not any(a == b or a.startswith(b + "/") or b.startswith(a + "/") for a in first for b in second)


def open_check(text, row):
    """A done high task without the line `- Check: ok`."""
    return (row.get("risk"), row.get("status")) == ("high", "done") and field(section(text, row["id"]) or "", "Check") != "ok"


def check(text, rows):
    errors = []
    stage = field(text, "Stage")
    if stage not in STAGES:
        errors.append(f"Stage is {stage!r}, expected one of: {', '.join(STAGES)}")
    if stage in STAGES[1:] and not re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", field(text, "Go") or ""):
        errors.append(f"Stage is {stage}, but Go holds no date")
    if not rows:
        errors.append("the Tasks table is empty")
    seen = set()
    for row in rows:
        name = row["id"]
        if row["cells"] != 6:
            errors.append(f"{name}: {row['cells']} cells, expected 6")
            seen.add(name)
            continue
        if name in seen:
            errors.append(f"{name}: the ID stands twice")
        if row["status"] not in STATUSES:
            errors.append(f"{name}: status {row['status']!r}, expected one of: {', '.join(STATUSES)}")
        if row["risk"] not in RISKS:
            errors.append(f"{name}: risk {row['risk']!r}, expected one of: {', '.join(RISKS)}")
        for need in re.findall(r"T-\d+", row["needs"]):
            if need not in seen:
                errors.append(f"{name}: depends on {need}, which does not stand above it")
        if row["status"] == "done" and not re.search(r"[0-9a-f]{7,}", row["commit"]):
            errors.append(f"{name}: done without a commit")
        body = section(text, name)
        if body is None:
            errors.append(f"{name}: no section '### {name}'")
        elif not re.search(r"^- \[[ x]\] ", body, re.M):
            errors.append(f"{name}: its section holds no criterion ('- [ ] ...')")
        seen.add(name)
    blocked = {row["id"] for row in rows if row.get("status") == "blocked"}
    for row in rows:
        if row.get("status") in ("todo", "in-progress"):
            if stage in ("final", "finished"):
                errors.append(f"{row['id']}: {row['status']}, but Stage is {stage}")
            for need in sorted(blocked & set(re.findall(r"T-\d+", row["needs"]))):
                errors.append(f"{row['id']}: depends on {need}, which is blocked: set it to blocked too")
    if stage in ("final", "finished"):
        errors += [f"{row['id']}: high, but its check is not ok yet, and Stage is {stage}" for row in rows if open_check(text, row)]
    if stage in STAGES[1:] and (field(text, "Repository") or "none yet").startswith(("none", "<")):
        errors.append("Repository holds neither a link nor `local only`")
    active = [row["id"] for row in rows if row.get("status") == "in-progress"]
    if len(active) > TOGETHER:
        errors.append(f"{len(active)} tasks are in progress, at most {TOGETHER} may be")
    elif len(active) == 2 and not apart(text, *active):
        errors.append(f"{active[0]} and {active[1]} are in progress together, but Touches shares a file or names none in backticks")
    return errors


def startable(text, rows):
    """The tasks to start now, beside those in progress."""
    done = {row["id"] for row in rows if row.get("status") == "done"}
    active, found = [row["id"] for row in rows if row.get("status") == "in-progress"], []
    for row in rows:
        if row.get("status") == "todo" and set(re.findall(r"T-\d+", row["needs"])) <= done and len(active) < TOGETHER:
            if all(apart(text, row["id"], other) for other in active):
                active.append(row["id"])
                found.append(row)
    return found


def replace_cells(text, task_id, **values):
    lines = text.split("\n")
    for number, line in enumerate(lines):
        if re.match(rf"\|[\s*`]*{task_id}[\s*`]*\|", line):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 6:
                raise ValueError(f"{task_id}: {len(cells)} cells, expected 6")
            for name, value in values.items():
                cells[("id", "task", "risk", "needs", "status", "commit").index(name)] = value
            lines[number] = "| " + " | ".join(cells) + " |"
            return "\n".join(lines).replace("|  |", "| |")
    raise ValueError(f"no task {task_id} in the table")


def set_verdict(text, task_id, word):
    match = re.search(rf"^### {task_id}\b.*?\n(.*?)(?=^##|\Z)", text, re.M | re.S)
    if match is None:
        raise ValueError(f"no section '### {task_id}'")
    body = match.group(1)
    new = re.sub(r"^- Check:.*$", f"- Check: {word}", body, count=1, flags=re.M) if field(body, "Check") is not None \
        else body.rstrip("\n") + f"\n- Check: {word}\n\n"
    return text[:match.start(1)] + new + text[match.end(1):]


def clock(text, step, stop):
    """Start or stop the clock of a step: a line `- <step> | <start> | <end> | <minutes> min` under Timings."""
    if "## Timings" not in text:
        text = text.rstrip("\n") + "\n\n## Timings\n"
    now, running = datetime.now().strftime(CLOCK), re.compile(rf"^- {re.escape(step)} \| ([\d: -]+) \| running$", re.M)
    found = running.search(text)
    if stop:
        if not found:
            raise ValueError(f"the clock of {step!r} is not running")
        minutes = round((datetime.strptime(now, CLOCK) - datetime.strptime(found.group(1), CLOCK)).total_seconds() / 60)
        return text[:found.start()] + f"- {step} | {found.group(1)} | {now} | {minutes} min" + text[found.end():]
    line = f"- {step} | {now} | running"
    if found:  # an interrupted step starts again
        return text[:found.start()] + line + text[found.end():]
    at = text.index("## Timings")
    after = re.search(r"^## ", text[at + 3:], re.M)
    end = at + 3 + after.start() if after else len(text)
    return text[:end].rstrip("\n") + "\n" + line + "\n" + ("\n" + text[end:] if after else "")


def times(text):
    rows = re.findall(r"^- (.+?) \| ([\d-]+ [\d:]+) \| ([\d-]+ [\d:]+) \| (\d+) min$", text, re.M)
    for step, _, _, minutes in rows:
        print(f"{minutes:>4} min  {step}")
    if rows:
        first, last = min(r[1] for r in rows), max(r[2] for r in rows)
        wall = round((datetime.strptime(last, CLOCK) - datetime.strptime(first, CLOCK)).total_seconds() / 60)
        print(f"steps: {sum(int(r[3]) for r in rows)} min; from the first start to the last end: {wall} min, breaks included")
    else:
        print("no finished step yet")


def change(text, words):
    """The new text for set, verdict, start and stop."""
    mode, name = words[0], words[1]
    if mode in ("start", "stop"):
        return clock(text, name, mode == "stop")
    row = next((r for r in tasks(text) if r["id"] == name), None)
    if row is None:
        raise ValueError(f"no task {name} in the table")
    word = words[2] if len(words) > 2 else ""
    if mode == "verdict":
        if word not in ("ok", "returned"):
            raise ValueError("verdict is ok or returned")
        return set_verdict(text, name, word)
    if word not in STATUSES:
        raise ValueError(f"status is one of: {', '.join(STATUSES)}")
    if word == "in-progress" and row["status"] != word and row not in startable(text, tasks(text)):
        raise ValueError(f"{name} cannot start now: `status` lists the tasks that can")
    commit = words[3] if len(words) > 3 else ""
    if word == "done" and not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ValueError(f"set {name} done <commit>: the commit is missing")
    text = replace_cells(text, name, status=word, **({"commit": commit[:10]} if word == "done" else {}))
    if word == "in-progress":
        return clock(text, name, stop=False)
    if f"- {name} | " in text and re.search(rf"^- {name} \| [\d: -]+ \| running$", text, re.M):
        text = clock(text, name, stop=True)
    return set_verdict(text, name, "pending") if word == "done" and row["risk"] == "high" else text


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    if mode not in ("status", "check", "times") and not (mode in ("set", "verdict", "start", "stop") and len(sys.argv) > 2):
        print(__doc__)
        return 2
    if not PLAN.is_file():
        print("no kb/plan.md yet: start with /build <spec> <repository link>")
        return 0
    text = PLAN.read_text(encoding="utf-8")
    if mode == "times":
        times(text)
        return 0
    if mode in ("set", "verdict", "start", "stop"):
        try:
            text = change(text, sys.argv[1:])
        except ValueError as error:
            print(f"ERROR {error}; nothing changed")
            return 1
        PLAN.write_bytes(text.encode("utf-8"))
        mode = "status"
    rows = tasks(text)
    errors = check(text, rows)
    if mode == "status":
        counts = ", ".join(f"{sum(r.get('status') == s for r in rows)} {s}" for s in STATUSES)
        print(f"stage: {field(text, 'Stage')}; repository: {field(text, 'Repository')}; tasks: {counts}")
        for row in rows:
            if row.get("status") == "in-progress":
                print(f"in work: {row['id']} {row['task']} (risk {row['risk']})")
        free = startable(text, rows) if field(text, "Stage") in ("checkpoint", "building") else []
        print("can start now: " + ("; ".join(f"{r['id']} {r['task']} (risk {r['risk']})" for r in free) or "none"))
        waiting = [f"{r['id']} ({field(section(text, r['id']) or '', 'Check') or 'pending'})" for r in rows if open_check(text, r)]
        if waiting:
            print("checks still open: " + ", ".join(waiting))
    for error in errors:
        print(f"ERROR {error}")
    if mode == "check" and not errors:
        print("plan: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
