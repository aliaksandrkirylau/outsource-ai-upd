#!/usr/bin/env python3
"""Mechanical checks of the knowledge base in kb/.

Run from anywhere: sh .claude/scripts/py.sh .claude/scripts/kb_lint.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.

Checks:
  - every row of a status table has as many cells as its header;
  - status words are the ones listed in .claude/rules/kb-conventions.md;
  - every referenced ID is defined in its home file or in kb/archive/ (task IDs are ticket keys and
    are checked only where the plan depends on them);
  - no em dash or en dash (kb/sent-messages.md is verbatim and exempt);
  - every Confluence citation (CF-<ID>) has a row in kb/sources/confluence-index.md, and the item was
    read (`Read` is not `no`) unless the citation says `CF-<ID> (excerpt)`; WARN when a cited item
    changed after it was read;
  - no citation of a research digest (`digest §N`): a fact cites its real source, in a form of
    kb/sources/README.md, section How to cite;
  - a task card carries every header field of kb/tasks/_template.md, its status agrees with its row
    in the Tasks table, and `Blocked from:` is filled exactly while the card is BLOCKED;
  - a card's `Risk:`, once the card is past DRAFT, is small, normal or high, a reason in parentheses allowed; the
    `check:` part of a criterion is auto, run or risk (older cards have neither: fine);
  - every file is UTF-8;
  - root kb files carry the Purpose and Last updated header (a date, or YYYY-MM-DD in the empty skeleton);
  - every notes file that kb/repos/README.md names exists;
  - the Tasks table keeps `Depends on` to ticket keys that are tasks or watched tickets of the plan,
    `Needs` to question IDs and `Requirements` to NFR IDs; every task card has a row in the Tasks table (WARN for a DRAFT card);
  - WARN: a cell of open-questions, actions or the plan that grew past 500 characters.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KB = ROOT / "kb"

STATUS_TABLES = {
    "open-questions.md": {"open", "sent", "deferred", "answered", "closed"},
    "actions.md": {"open", "done", "dropped"},
    "risks.md": {"open", "watching", "closed"},
    "discrepancies.md": {"open", "resolved", "noted"},
    "backlog.md": {"open", "planned", "done", "dropped"},
    "delivery-plan.md": {"todo", "in-progress", "in-review", "blocked", "done", "dropped"},
    "requirements.md": {"in-force", "proposed", "dropped"},
}
# Tables checked for their cell count only, besides every file in kb/repos/ and kb/areas/.
CELL_COUNT_ONLY = [
    "sources/README.md", "sources/confluence-index.md", "overview.md", "people.md", "comms.md", "glossary.md",
    "architecture.md", "environments.md", "process.md",
]
# A Confluence item is cited as CF-<content ID>; its row lives in sources/confluence-index.md.
CONFLUENCE_INDEX = "sources/confluence-index.md"
LONG_CELL_FILES = {"open-questions.md", "actions.md", "delivery-plan.md"}
LONG_CELL = 500
TASK_STATUS = {"DRAFT", "CONFIRMED", "IN-PROGRESS", "READY-FOR-CHECK", "IN-REVIEW", "DONE", "BLOCKED"}
# Card status -> status of its row in the Tasks table (.claude/rules/kb-conventions.md, section Status words).
PLAN_STATUS = {
    "DRAFT": "todo", "CONFIRMED": "todo", "IN-PROGRESS": "in-progress", "READY-FOR-CHECK": "in-progress",
    "IN-REVIEW": "in-review", "DONE": "done", "BLOCKED": "blocked",
}
# A task ID is the key of its ticket (CLAUDE.md, Project). Other ticket keys in the text are outside references.
TASK_KEY = r"[A-Z][A-Z0-9]{1,9}-\d+"
DASHES = "\u2013\u2014"
RISK = r"(?:small|normal|high)(?:\s*\(.+\))?"
CHECK = {"auto", "run", "risk"}
OPTIONAL_FIELDS = {"Risk"}  # a card without it is older than the field

# prefix -> (reference pattern, definition pattern, home files relative to kb/)
IDS = {
    "D": (r"\bD-\d{3}\b", r"^### (D-\d{3})", ["decisions.md"]),
    "Q": (r"\bQ-\d{2,}\b", r"^\| (Q-\d+) ", ["open-questions.md"]),
    "A": (r"\bA-\d{2,}\b", r"^\| (A-\d+) ", ["actions.md"]),
    "BL": (r"\bBL-\d+\b", r"^\| (BL-\d+) ", ["backlog.md"]),
    "X": (r"\bX-\d+\b", r"^\| (X-\d+) ", ["discrepancies.md"]),
    "R": (r"\b(?:R|B|TD)-\d{2}\b", r"^\| ((?:R|B|TD)-\d+) ", ["risks.md"]),
    "NFR": (r"\bNFR-\d+\b", r"^\| (NFR-\d+) ", ["requirements.md"]),
    "S": (r"\bS-\d{2}\b", r"^\| (S-\d+) ", ["sources/README.md"]),
}

errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


@lru_cache(maxsize=None)
def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        errors.append(f"{rel(path)}: not UTF-8 (byte {error.start}): save the file as UTF-8")
        return path.read_text(encoding="utf-8", errors="replace")


def cells(line: str) -> list[str]:
    """Split a table row into cells, ignoring pipes in code spans and escaped pipes."""
    masked = re.sub(r"`[^`]*`", lambda m: m.group(0).replace("|", "\x00"), line.strip())
    masked = masked.replace("\\|", "\x00")
    return [c.strip().replace("\x00", "|") for c in masked.strip("|").split("|")]


def is_separator(row: list[str]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", c) for c in row)


def tables(path: Path):
    """Yield (header, [(line_number, row), ...]) for every table outside code blocks."""
    header: list[str] | None = None
    rows: list[tuple[int, list[str]]] = []
    in_code = False
    for number, line in enumerate(read(path).split("\n"), 1):
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("|"):
            row = cells(line)
            if header is None:
                header = row
            elif not is_separator(row):
                rows.append((number, row))
            continue
        if header is not None:
            yield header, rows
        header, rows = None, []
    if header is not None:
        yield header, rows


def check_tables(path: Path, allowed: set[str] | None) -> None:
    name = path.name
    for header, rows in tables(path):
        status_at = header.index("Status") if "Status" in header else None
        for number, row in rows:
            if len(row) != len(header):
                errors.append(
                    f"{rel(path)}:{number} row {row[0]} has {len(row)} cells, the header has {len(header)}"
                )
                continue
            if allowed is not None and status_at is not None:
                word = re.match(r"[A-Za-z-]*", row[status_at]).group(0)
                if word not in allowed:
                    errors.append(
                        f"{rel(path)}:{number} row {row[0]} has status '{row[status_at][:30]}', "
                        f"allowed: {', '.join(sorted(w for w in allowed if w))}"
                    )
            if name in LONG_CELL_FILES and path.parent.name != "archive":
                for title, cell in zip(header, row):
                    if len(cell) > LONG_CELL:
                        warnings.append(
                            f"{rel(path)}:{number} row {row[0]}, cell '{title}' has {len(cell)} characters: "
                            "keep the current state, the history lives in meetings/"
                        )
        if name == "delivery-plan.md" and "Needs" in header and "Depends on" in header:
            for number, row in rows:
                if len(row) != len(header):
                    continue
                for title, pattern in (("Depends on", TASK_KEY), ("Needs", r"Q-\d{2,}"), ("Requirements", r"NFR-\d+")):
                    if title not in header:
                        continue
                    cell = row[header.index(title)]
                    if cell and not re.fullmatch(rf"{pattern}(, {pattern})*", cell):
                        errors.append(
                            f"{rel(path)}:{number} row {row[0]}, cell '{title}' must hold only IDs "
                            f"separated by ', ' (prose goes to Notes): '{cell[:50]}'"
                        )


def check_plan() -> None:
    """Tasks and watched tickets of the plan: dependencies point inside the plan, every card has a row."""
    plan = KB / "delivery-plan.md"
    if not plan.exists():
        return
    tasks: set[str] = set()
    status: dict[str, str] = {}
    watched: set[str] = set()
    depends: list[tuple[int, str, str]] = []
    for header, rows in tables(plan):
        if "Depends on" in header and "ID" in header:
            for number, row in rows:
                if len(row) != len(header):
                    continue
                key = row[header.index("ID")]
                if not re.fullmatch(TASK_KEY, key):
                    errors.append(f"{rel(plan)}:{number} task ID '{key[:30]}' is not a ticket key (KEY-<number>)")
                    continue
                tasks.add(key)
                if "Status" in header:
                    status[key] = re.match(r"[a-z-]*", row[header.index("Status")]).group(0)
                for dependency in re.findall(TASK_KEY, row[header.index("Depends on")]):
                    depends.append((number, key, dependency))
        elif header and header[0] == "Key":
            for number, row in rows:
                if re.fullmatch(TASK_KEY, row[0]):
                    watched.add(row[0])
                else:
                    errors.append(f"{rel(plan)}:{number} watched ticket '{row[0][:30]}' is not a ticket key")
    for number, key, dependency in depends:
        if dependency not in tasks | watched:
            errors.append(
                f"{rel(plan)}:{number} row {key} depends on {dependency}, which is neither a task "
                "nor a watched ticket of the plan"
            )
    for path in cards():
        key = re.match(TASK_KEY, path.name)
        if key and key.group(0) not in tasks:
            # /task adds the row of a ticket the board did not list right after it created the DRAFT card.
            draft = header_fields(path).get("Status", (0, ""))[1] == "DRAFT"
            (warnings if draft else errors).append(f"{rel(path)}:1 the card has no row in the Tasks table of delivery-plan.md")
        elif key:
            check_card(path, status.get(key.group(0), ""))


def cards() -> list[Path]:
    return [p for p in sorted((KB / "tasks").glob("*.md")) if re.match(TASK_KEY + "-", p.name)]


def check_repo_notes() -> None:
    """Every notes file named in the Cloned table of kb/repos/README.md exists."""
    readme = KB / "repos" / "README.md"
    if not readme.exists():
        return
    for header, rows in tables(readme):
        if "Notes file" not in header:
            continue
        for number, row in rows:
            name = row[header.index("Notes file")].strip("` ") if len(row) == len(header) else ""
            missing = not (ROOT / name).exists() and not (KB / "repos" / name).exists()
            if name and not re.search(r"[<>]|none", name) and missing:
                errors.append(f"{rel(readme)}:{number} names the notes file '{name}', which does not exist")


def header_fields(path: Path) -> dict[str, tuple[int, str]]:
    """The `- Label: value` lines of a card before its first section."""
    fields: dict[str, tuple[int, str]] = {}
    for number, line in enumerate(read(path).split("\n"), 1):
        if line.startswith("## "):
            break
        match = re.match(r"^- ([A-Z][A-Za-z ]*):(.*)$", line)
        if match and match.group(1) not in fields:
            fields[match.group(1)] = (number, match.group(2).strip())
    return fields


def check_card(path: Path, row_status: str) -> None:
    """A card against the template's header, against its plan row and against itself."""
    template = KB / "tasks" / "_template.md"
    fields = header_fields(path)
    if template.exists():
        for label in header_fields(template):
            if label not in fields and label not in OPTIONAL_FIELDS:
                errors.append(f"{rel(path)}:1 the card has no header field '{label}:' (kb/tasks/_template.md)")
    if "Status" not in fields:
        return
    number, value = fields["Status"]
    word = value.split(" ")[0].rstrip(":")
    expected = PLAN_STATUS.get(word)
    if expected and row_status and row_status not in (expected, "dropped"):
        line = f"{rel(path)}:{number} the card is {word}, its row in delivery-plan.md is '{row_status}' (expected '{expected}')"
        # The row is set to blocked one step before the card: the question needs its ID first.
        (warnings if row_status == "blocked" else errors).append(line)
    blocked_from = fields.get("Blocked from", (number, ""))[1]
    if word == "BLOCKED":
        if not re.search(r"\bQ-\d{2,}\b", value):
            errors.append(f"{rel(path)}:{number} a BLOCKED card names its question: 'BLOCKED: Q-NN'")
        if blocked_from not in TASK_STATUS - {"BLOCKED"}:
            errors.append(f"{rel(path)}:{number} a BLOCKED card needs 'Blocked from:' with the status it had")
    elif blocked_from:
        errors.append(f"{rel(path)}:{number} 'Blocked from:' is filled, the card is not BLOCKED")


def check_risk() -> None:
    """The `Risk:` header and the `check:` part of the criteria; both are optional."""
    for path in cards():
        fields = header_fields(path)
        number, risk = fields.get("Risk", (0, ""))
        if number and fields.get("Status", (0, ""))[1] != "DRAFT" and not re.fullmatch(RISK, risk):
            errors.append(f"{rel(path)}:{number} `Risk:` is '{risk[:40]}', allowed: small, normal, high, "
                          "with a reason in parentheses if needed")
        found = re.search(r"^#+ Acceptance criteria[^\n]*\n(.*?)(?=^#|\Z)", read(path), re.M | re.S)
        for criterion in re.split(r"^(?=- )", found.group(1), flags=re.M) if found else ():
            name = re.match(r"- \[[ xX]\] (AC-\w+):", criterion)
            for part in cells(" ".join(criterion.split("\n\n")[0].split()))[1:] if name else ():
                if part.startswith("check:") and part[len("check:"):].strip() not in CHECK:
                    errors.append(f"{rel(path)}: {name.group(1)} has `{part[:40]}`, allowed after `check:`: auto, run, risk")


def check_headers() -> None:
    for path in sorted(KB.glob("*.md")) + sorted((KB / "archive").glob("*.md")):
        head = "\n".join(read(path).split("\n")[:6])
        if "Purpose:" not in head or not re.search(r"Last updated: (\d{4}-\d{2}-\d{2}|YYYY-MM-DD)", head):
            errors.append(f"{rel(path)}:1 header needs 'Purpose:' and 'Last updated: YYYY-MM-DD'")


def check_statuses_in_entries() -> None:
    decisions = KB / "decisions.md"
    if decisions.exists():
        in_code = False
        for number, line in enumerate(read(decisions).split("\n"), 1):
            if line.startswith("```"):
                in_code = not in_code
            if in_code or not line.startswith("- Status:"):
                continue
            value = line[len("- Status:"):].strip()
            if value not in ("proposed", "accepted") and not re.fullmatch(r"superseded by D-\d{3}", value):
                errors.append(f"{rel(decisions)}:{number} decision status '{value}'")
    for path in cards():
        for number, line in enumerate(read(path).split("\n")[:20], 1):
            if line.startswith("- Status:"):
                word = line[len("- Status:"):].strip().split(" ")[0].rstrip(":")
                if word not in TASK_STATUS:
                    errors.append(f"{rel(path)}:{number} task status '{word}'")


def check_dashes(files: list[Path]) -> None:
    for path in files:
        if path.name == "sent-messages.md":
            continue
        for number, line in enumerate(read(path).split("\n"), 1):
            if any(d in line for d in DASHES):
                errors.append(f"{rel(path)}:{number} em or en dash")


def check_ids(files: list[Path]) -> None:
    texts = {path: read(path) for path in files}
    for prefix, (ref, definition, homes) in IDS.items():
        defined: set[str] = set()
        for home in homes:
            for path in (KB / home, KB / "archive" / Path(home).name):
                if path.exists():
                    defined |= set(re.findall(definition, read(path), re.M))
        for path, text in texts.items():
            for number, line in enumerate(text.split("\n"), 1):
                for found in re.findall(ref, line):
                    if found not in defined:
                        errors.append(f"{rel(path)}:{number} {found} is not defined in {' or '.join(homes)}")


def check_confluence_refs(files: list[Path]) -> None:
    """Every CF-<ID> cited in kb/ has a row in the Confluence index."""
    index = KB / CONFLUENCE_INDEX
    if not index.exists():
        return
    known: dict[str, tuple[str, str]] = {}  # content ID -> (Modified, Read)
    for header, rows in tables(index):
        if "ID" not in header or "Read" not in header:
            continue
        for _, row in rows:
            if len(row) == len(header) and re.fullmatch(r"\d{6,}", row[header.index("ID")]):
                modified = row[header.index("Modified")] if "Modified" in header else ""
                known[row[header.index("ID")]] = (modified, row[header.index("Read")])
    stamp = re.compile(r"(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?")
    changed: set[str] = set()
    for path in files:
        if path == index:
            continue
        for number, line in enumerate(read(path).split("\n"), 1):
            for found, tail in re.findall(r"\bCF-(\d+)\b((?: §[^\s,;)]+)?(?: \(excerpt\))?)", line):
                if found not in known:
                    errors.append(f"{rel(path)}:{number} CF-{found} has no row in {CONFLUENCE_INDEX}")
                    continue
                modified, seen = known[found]
                excerpt = "(excerpt)" in tail
                if seen.strip().lower().startswith("no") and not excerpt:
                    errors.append(
                        f"{rel(path)}:{number} CF-{found} is cited and was never read (Read = no in {CONFLUENCE_INDEX}): "
                        "read the page, or write the citation as 'CF-<ID> (excerpt)'"
                    )
                elif excerpt and not seen.strip().lower().startswith("no"):
                    warnings.append(f"{rel(path)}:{number} CF-{found} is marked (excerpt), the index says it was read: drop the mark")
                was_modified, was_read = stamp.search(modified), stamp.search(seen)
                if was_modified and was_read and found not in changed:
                    both_timed = was_modified.group(2) and was_read.group(2)
                    later = (
                        was_modified.group(0) > was_read.group(0) if both_timed
                        else was_modified.group(1) > was_read.group(1)
                    )
                    if later:
                        changed.add(found)
                        warnings.append(
                            f"{rel(path)}:{number} CF-{found} changed ({modified}) after it was read ({seen}): "
                            "read it again and check the facts that cite it"
                        )


def check_citation_forms(files: list[Path]) -> None:
    """A research digest in local/ is raw material, never a source."""
    for path in files:
        for number, line in enumerate(read(path).split("\n"), 1):
            if re.search(r"\bdigest §", line):
                errors.append(
                    f"{rel(path)}:{number} cites a research digest ('digest §'): cite the real source "
                    "(kb/sources/README.md, section How to cite)"
                )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    if not KB.is_dir():
        print(f"kb lint: no kb folder at {KB}")
        return 1
    files = [p for p in sorted(KB.rglob("*.md")) if "prep" not in p.relative_to(KB).parts]
    for name, allowed in STATUS_TABLES.items():
        for path in (KB / name, KB / "archive" / name):
            if path.exists():
                check_tables(path, allowed)
    extra = sorted((KB / "repos").glob("*.md")) + sorted((KB / "areas").glob("*.md"))
    for path in [KB / n for n in CELL_COUNT_ONLY] + extra:
        if path.exists():
            check_tables(path, None)
    check_repo_notes()
    check_headers()
    check_plan()
    check_risk()
    check_statuses_in_entries()
    check_dashes(files)
    check_ids(files)
    check_confluence_refs(files)
    check_citation_forms(files)
    for line in errors:
        print("ERROR", line)
    for line in warnings:
        print("WARN ", line)
    if errors or warnings:
        print(f"kb lint: {len(errors)} errors, {len(warnings)} warnings")
    else:
        print("kb lint: clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
