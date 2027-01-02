#!/usr/bin/env python3
"""State of kb/plan.md, the one state file of a personal project. The orchestrator changes it through lane.py and this script.

  P="sh .claude/scripts/py.sh .claude/scripts/plan.py"
  $P status                        stage, counts, waves, what is in work, what can start now, open checks
  $P check                         errors of the plan; exit code 1 when there is one
  $P waves                         which tasks run together and how deep the chain of dependencies is
  $P set T-03 blocked|todo         the status of a task by hand; lane.py open and land set in-progress and done
  $P verdict 2 ok|returned|known   the result of the check of wave 2; known: returned twice, the points are written down
  $P start "<step>", stop "<step>" the clock of any other step ("walk-through")
  $P times                         minutes per step and in all

A wave is the depth of a task in the chain of dependencies: the first task, the skeleton, is wave 1; every other task
stands one wave behind its deepest dependency. Tasks start as soon as what they depend on is done, up to TOGETHER at the
same time; the tasks behind the skeleton wait until its check is ok. A line `- Wave N | <from>..<to> | <tasks> | <state>`
under Waves is one check: of the done tasks no check has seen, once the shallowest wave among them is complete.

Checks: the stage, a Go date and the repository once the run is building, no open task in the last stages, no open wave
check and no unchecked task when finished, no open task behind a blocked one, known status and risk words, unique IDs,
dependencies that exist and stand earlier in the table, every task rests on the first one, at most MAX_WAVES waves
without a written reason (`- Long chain:`), a filled section Boundaries, a section with criteria per task, a commit for
every done task, at most TOGETHER tasks in progress, and only when they share no file under Touches. Under Coverage: every
feature of the spec names tasks of the table or says `not built: <reason>`, every task after the skeleton serves a feature,
and when finished every feature that was built holds the word of the walk-through.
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
TOGETHER = 4  # tasks in work at the same time
MAX_WAVES = 4  # depth of the chain of dependencies; a deeper plan needs `- Long chain: <reason>`
VERDICTS = ("pending", "ok", "returned", "known")
WALKED = ("works", "partial", "missing", "differs", "not checked")  # what the walk-through says about a feature
WAVE = re.compile(r"^- Wave (\d+) \| (\S+) \| ([^|\n]*) \| (\w+)$", re.M)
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


def part(text, name):
    """The text of the section `## <name>` without its comments."""
    match = re.search(rf"^## {name}\b.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S).strip() if match else ""


def needs(row):
    return re.findall(r"T-\d+", row.get("needs") or "")


def depths(rows):
    """The wave of each task: 1 for the one that rests on nothing, else one behind its deepest dependency."""
    depth = {}
    for row in rows:  # a dependency stands above its task, `check` says so
        depth[row["id"]] = 1 + max((depth.get(need, 0) for need in needs(row)), default=0)
    return depth


def chain(rows, depth):
    """The longest chain of dependencies, from the skeleton to its deepest task."""
    by_id, name, path = {row["id"]: row for row in rows}, max(depth, key=depth.get), []
    while name:
        path.append(name)
        name = max((need for need in needs(by_id[name]) if need in depth), key=depth.get, default=None)
    return path[::-1]


def waves(text):
    """The wave checks written so far, oldest first."""
    return [{"n": int(m.group(1)), "span": m.group(2), "tasks": re.findall(r"T-\d+", m.group(3)), "state": m.group(4)}
            for m in WAVE.finditer(text)]


def due(text, rows):
    """The done tasks no wave check has seen, once the shallowest wave among them is complete; else nothing."""
    seen, depth = {name for wave in waves(text) for name in wave["tasks"]}, depths(rows)
    fresh = [row["id"] for row in rows if row.get("status") == "done" and row["id"] not in seen]
    level = min((depth[name] for name in fresh), default=0)
    return [] if any(row.get("status") in ("todo", "in-progress") and depth[row["id"]] <= level for row in rows) else fresh


def coverage(text):
    """The rows of Coverage as lists of cells, without the header and its line."""
    lines = [line.strip() for line in part(text, "Coverage").split("\n") if line.strip().startswith("|")]
    return [[cell.strip() for cell in re.sub(r"^\||\|$", "", line).split("|")] for line in lines[2:]]


def check_coverage(text, rows):
    """No feature of the spec without a task or a reason, no task without a feature, a word for each one in the end."""
    features = coverage(text)
    if not features:
        return ["the section Coverage is empty: one row per feature of the spec, with its tasks or `not built: <reason>`"]
    errors, known, served = [], {row["id"] for row in rows}, set()
    for cells in features:
        name = cells[0][:60] or "a row without a feature"
        served.update(re.findall(r"T-\d+", " ".join(cells[1:])))
        if len(cells) != 3:
            errors.append(f"Coverage, {name}: {len(cells)} cells, expected 3")
            continue
        built, word = re.findall(r"T-\d+", cells[1]), cells[2]
        if re.match(r"not built: *\S", cells[1]):
            continue
        if not built:
            errors.append(f"Coverage, {name}: names no task and no reason (`not built: <reason>`)")
        errors += [f"Coverage, {name}: {task} is not in the Tasks table" for task in built if task not in known]
        if word and word not in WALKED:
            errors.append(f"Coverage, {name}: walk-through {word!r}, expected one of: {', '.join(WALKED)}")
        elif not word and field(text, "Stage") == "finished":
            errors.append(f"Coverage, {name}: no word of the walk-through, and Stage is finished")
    return errors + [f"{row['id']}: serves no feature under Coverage: nobody asked for it, or a row is missing"
                     for row in rows[1:] if row["id"] not in served]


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
        for need in needs(row):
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
            for need in sorted(blocked & set(needs(row))):
                errors.append(f"{row['id']}: depends on {need}, which is blocked: set it to blocked too")
    if stage == "finished":
        errors += [f"wave {wave['n']}: its check is {wave['state']}, and Stage is finished" for wave in waves(text)
                   if wave["state"] not in ("ok", "known")]
        errors += [f"{name}: done, but no wave check has seen it, and Stage is finished" for name in due(text, rows)]
    depth = depths(rows)
    errors += [f"{row['id']}: rests on nothing; every task after the first rests on the skeleton {rows[0]['id']} (Depends on)"
               for row in rows[1:] if depth[row["id"]] == 1]
    if rows and max(depth.values()) > MAX_WAVES and not field(text, "Long chain"):
        errors.append(f"the plan is {max(depth.values())} waves deep ({' > '.join(chain(rows, depth))}), at most {MAX_WAVES}: let the "
                      "tasks rest on the Boundaries instead of on each other, or write the reason as `- Long chain: <why>`")
    if rows and not part(text, "Boundaries"):
        errors.append("the section Boundaries is empty: the skeleton is built from it and every later task rests on it")
    if rows:
        errors += check_coverage(text, rows)
    if stage in STAGES[1:] and (field(text, "Repository") or "none yet").startswith(("none", "<")):
        errors.append("Repository holds neither a link nor `local only`")
    active = [row["id"] for row in rows if row.get("status") == "in-progress"]
    if len(active) > TOGETHER:
        errors.append(f"{len(active)} tasks are in progress, at most {TOGETHER} may be")
    errors += [f"{one} and {other} are in progress together, but Touches shares a file or names none in backticks"
               for at, one in enumerate(active[:TOGETHER]) for other in active[at + 1:TOGETHER] if not apart(text, one, other)]
    return errors


def startable(text, rows):
    """The tasks to start now, beside those in progress."""
    done, depth = {row["id"] for row in rows if row.get("status") == "done"}, depths(rows)
    skeleton = any(wave["n"] == 1 and wave["state"] in ("ok", "known") for wave in waves(text))
    active, found = [row["id"] for row in rows if row.get("status") == "in-progress"], []
    for row in rows:
        if row.get("status") == "todo" and set(needs(row)) <= done and len(active) < TOGETHER:
            if (skeleton or depth[row["id"]] == 1) and all(apart(text, row["id"], other) for other in active):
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


def add_line(text, heading, line):
    """Add a line at the end of the section `heading`; the section is made at the end of the file when it is missing."""
    if heading not in text:
        text = text.rstrip("\n") + f"\n\n{heading}\n"
    at = text.index(heading)
    after = re.search(r"^## ", text[at + 3:], re.M)
    end = at + 3 + after.start() if after else len(text)
    return text[:end].rstrip("\n") + "\n" + line + "\n" + ("\n" + text[end:] if after else "")


def add_wave(text, span, names):
    """Write the next wave check as pending; return the text and its number."""
    number = len(waves(text)) + 1
    return add_line(text, "## Waves", f"- Wave {number} | {span} | {', '.join(names)} | pending"), number


def set_wave(text, number, word, span=None):
    found = next((m for m in WAVE.finditer(text) if m.group(1) == str(number)), None)
    if found is None:
        raise ValueError(f"no wave {number} under Waves")
    if word not in VERDICTS:
        raise ValueError(f"verdict is one of: {', '.join(VERDICTS)}")
    text = text[:found.start()] + f"- Wave {number} | {span or found.group(2)} | {found.group(3)} | {word}" + text[found.end():]
    step = f"check wave {number}"
    if word == "pending":
        return clock(text, step, stop=False)
    return clock(text, step, stop=True) if re.search(rf"^- {step} \| [\d: -]+ \| running$", text, re.M) else text


def clock(text, step, stop):
    """Start or stop the clock of a step: a line `- <step> | <start> | <end> | <minutes> min` under Timings."""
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
    return add_line(text, "## Timings", line)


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
    word = words[2] if len(words) > 2 else ""
    if mode == "verdict":
        return set_wave(text, name, word)
    row = next((r for r in tasks(text) if r["id"] == name), None)
    if row is None:
        raise ValueError(f"no task {name} in the table")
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
    return clock(text, name, stop=True) if re.search(rf"^- {name} \| [\d: -]+ \| running$", text, re.M) else text


def show_waves(text, rows):
    """The lines of `waves`: the tasks of each wave and the pairs in it that cannot run together."""
    depth = depths(rows)
    for level in range(1, max(depth.values(), default=0) + 1):
        names = [row["id"] for row in rows if depth[row["id"]] == level]
        yield f"wave {level} ({len(names)}): " + ", ".join(names)
        pairs = [f"{one} and {other}" for at, one in enumerate(names) for other in names[at + 1:] if not apart(text, one, other)]
        if pairs:
            yield "  one after the other, Touches shares a file or names none: " + "; ".join(pairs)
    if rows:
        yield f"{max(depth.values())} waves, at most {MAX_WAVES} without a reason; the longest chain: {' > '.join(chain(rows, depth))}"


def show(text, rows):
    """The lines of `status`."""
    counts = ", ".join(f"{sum(r.get('status') == s for r in rows)} {s}" for s in STATUSES)
    yield f"stage: {field(text, 'Stage')}; repository: {field(text, 'Repository')}; tasks: {counts}"
    depth = depths(rows)
    levels = [[row for row in rows if depth[row["id"]] == level] for level in range(1, max(depth.values(), default=0) + 1)]
    yield "waves: " + (" | ".join(f"{at}: {sum(r.get('status') in ('done', 'blocked') for r in level)} of {len(level)}"
                                  for at, level in enumerate(levels, 1)) or "none")
    for row in rows:
        if row.get("status") == "in-progress":
            yield f"in work: {row['id']} {row['task']} (risk {row['risk']})"
    free = startable(text, rows) if field(text, "Stage") in ("checkpoint", "building") else []
    yield "can start now: " + ("; ".join(f"{r['id']} {r['task']} (risk {r['risk']})" for r in free) or "none")
    waiting = [f"wave {wave['n']} ({wave['state']})" for wave in waves(text) if wave["state"] not in ("ok", "known")]
    if waiting:
        yield "checks still open: " + ", ".join(waiting)
    if due(text, rows):
        yield "a wave is complete and not closed: lane.py close (" + ", ".join(due(text, rows)) + ")"


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    if mode not in ("status", "check", "times", "waves") and not (mode in ("set", "verdict", "start", "stop") and len(sys.argv) > 2):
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
    if mode in ("status", "waves"):
        print("\n".join(show(text, rows) if mode == "status" else show_waves(text, rows)))
    for error in errors:
        print(f"ERROR {error}")
    if mode == "check" and not errors:
        print("plan: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
