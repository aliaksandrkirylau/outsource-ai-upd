#!/usr/bin/env python3
"""State of kb/plan.md, the one state file of a personal project.

  sh .claude/scripts/py.sh .claude/scripts/plan.py status    stage, counts, the next task
  sh .claude/scripts/py.sh .claude/scripts/plan.py check     errors of the plan; exit code 1 when there is one

Checks: the stage, a Go date and the repository once the run is building, no open task in the last stages or behind a blocked one, known status and risk words, unique IDs, dependencies that exist
and stand earlier in the table, a section with criteria per task, a commit for every done task, and no more than
one task in progress.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "kb" / "plan.md"
STAGES = ("checkpoint", "building", "final", "finished")
STATUSES = ("todo", "in-progress", "done", "blocked")
RISKS = ("small", "normal", "high")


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
    if stage in STAGES[1:] and (field(text, "Repository") or "none yet").startswith(("none", "<")):
        errors.append("Repository holds neither a link nor `local only`")
    if sum(row.get("status") == "in-progress" for row in rows) > 1:
        errors.append("more than one task is in progress")
    return errors


def next_task(rows):
    done = {row["id"] for row in rows if row.get("status") == "done"}
    for row in rows:
        if row.get("status") == "in-progress":
            return row
    for row in rows:
        if row.get("status") == "todo" and set(re.findall(r"T-\d+", row["needs"])) <= done:
            return row
    return None


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    if mode not in ("status", "check"):
        print(__doc__)
        return 2
    if not PLAN.is_file():
        print("no kb/plan.md yet: start with /build <spec> <repository link>")
        return 0
    text = PLAN.read_text(encoding="utf-8")
    rows = tasks(text)
    errors = check(text, rows)
    if mode == "status":
        counts = ", ".join(f"{sum(r.get('status') == s for r in rows)} {s}" for s in STATUSES)
        print(f"stage: {field(text, 'Stage')}; repository: {field(text, 'Repository')}; tasks: {counts}")
        row = next_task(rows)
        print(f"next: {row['id']} {row['task']} (risk {row['risk']}, {row['status']})" if row else "next: none")
    for error in errors:
        print(f"ERROR {error}")
    if mode == "check" and not errors:
        print("plan: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
