#!/usr/bin/env python3
"""Mechanical checks of the knowledge base in kb/.

Run from anywhere: python3 -I .claude/scripts/kb_lint.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.

Checks:
  - every row of a status table has as many cells as its header;
  - status words are the ones listed in .claude/rules/kb-conventions.md;
  - every referenced ID is defined in its home file or in kb/archive/ (a task ID also by its card file);
  - no em dash or en dash (kb/sent-messages.md is verbatim and exempt);
  - root kb files carry the Purpose and Last updated header;
  - the Tasks table keeps `Depends on` to task IDs, `Needs` to question IDs, `Requirements` to FR and NFR IDs
    and `Week` to `Week <n>`;
  - a task card criterion marked `(assumed)` has its `- AC-N (assumed):` question under Open questions and,
    from CONFIRMED on, its Q-NN in the `- Assumptions logged:` line of Approval;
  - WARN: a cell of open-questions, actions or the plan that grew past 500 characters.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KB = ROOT / "kb"

STATUS_TABLES = {
    "open-questions.md": {"open", "sent", "deferred", "answered", "closed"},
    "actions.md": {"open", "done", "dropped"},
    "risks.md": {"open", "watching", "closed"},
    "discrepancies.md": {"open", "resolved", "noted"},
    "backlog.md": {"open", "planned", "done", "dropped"},
    "delivery-plan.md": {"todo", "in-progress", "blocked", "done", "dropped"},
    "requirements.md": {"todo", "in-progress", "blocked", "done", "dropped", ""},
}
# Tables checked for their cell count only. Add project-specific kb files here (a domain or access model).
CELL_COUNT_ONLY = ["sources/README.md", "architecture.md"]
LONG_CELL_FILES = {"open-questions.md", "actions.md", "delivery-plan.md"}
LONG_CELL = 500
TASK_STATUS = {"DRAFT", "CONFIRMED", "IN-PROGRESS", "READY-FOR-CHECK", "DONE", "BLOCKED"}
DASHES = "\u2013\u2014"

# prefix -> (reference pattern, definition pattern, home files relative to kb/)
IDS = {
    "D": (r"\bD-\d{3}\b", r"^### (D-\d{3})", ["decisions.md"]),
    "Q": (r"\bQ-\d{2,}\b", r"^\| (Q-\d+) ", ["open-questions.md"]),
    "A": (r"\bA-\d{2,}\b", r"^\| (A-\d+) ", ["actions.md"]),
    "BL": (r"\bBL-\d+\b", r"^\| (BL-\d+) ", ["backlog.md"]),
    "X": (r"\bX-\d+\b", r"^\| (X-\d+) ", ["discrepancies.md"]),
    "R": (r"\b(?:R|B|TD)-\d{2}\b", r"^\| ((?:R|B|TD)-\d+) ", ["risks.md"]),
    "T": (r"\bT-\d{3}\b", r"^\| (T-\d{3}) ", ["delivery-plan.md"]),
    "FR": (r"\b(?:FR|NFR)-\d+\b", r"^\| ((?:FR|NFR)-\d+) ", ["requirements.md"]),
    "S": (r"\bS-\d{2}\b", r"^\| (S-\d+) ", ["sources/README.md"]),
}

errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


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
    for number, line in enumerate(path.read_text().split("\n"), 1):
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
                for title, pattern in (("Depends on", r"T-\d{3}"), ("Needs", r"Q-\d{2,}"),
                                       ("Requirements", r"(?:FR|NFR)-\d+"), ("Week", r"Week \d+")):
                    if title not in header:
                        continue
                    cell = row[header.index(title)]
                    if cell and not re.fullmatch(rf"{pattern}(, {pattern})*", cell):
                        shape = "`Week <n>`" if title == "Week" else "IDs separated by ', '"
                        errors.append(
                            f"{rel(path)}:{number} row {row[0]}, cell '{title}' must hold only {shape} "
                            f"(prose goes to Notes): '{cell[:50]}'"
                        )


def check_headers() -> None:
    for path in sorted(KB.glob("*.md")) + sorted((KB / "archive").glob("*.md")):
        head = "\n".join(path.read_text().split("\n")[:6])
        if "Purpose:" not in head or not re.search(r"Last updated: \d{4}-\d{2}-\d{2}", head):
            errors.append(f"{rel(path)}:1 header needs 'Purpose:' and 'Last updated: YYYY-MM-DD'")


def check_statuses_in_entries() -> None:
    decisions = KB / "decisions.md"
    if decisions.exists():
        in_code = False
        for number, line in enumerate(decisions.read_text().split("\n"), 1):
            if line.startswith("```"):
                in_code = not in_code
            if in_code or not line.startswith("- Status:"):
                continue
            value = line[len("- Status:"):].strip()
            if value not in ("proposed", "accepted") and not re.fullmatch(r"superseded by D-\d{3}", value):
                errors.append(f"{rel(decisions)}:{number} decision status '{value}'")
    for path in sorted((KB / "tasks").glob("T-*.md")):
        for number, line in enumerate(path.read_text().split("\n")[:20], 1):
            if line.startswith("- Status:"):
                word = line[len("- Status:"):].strip().split(" ")[0].rstrip(":")
                if word not in TASK_STATUS:
                    errors.append(f"{rel(path)}:{number} task status '{word}'")


def section(text: str, heading: str) -> str:
    """The text under a Markdown heading (any level) up to the next heading of the same or a higher level."""
    match = re.search(rf"^(#+) {re.escape(heading)}\s*$", text, re.M)
    if not match:
        return ""
    rest = text[match.end():]
    end = re.search(rf"^#{{1,{len(match.group(1))}}} ", rest, re.M)
    return rest[:end.start()] if end else rest


def check_assumptions() -> None:
    for path in sorted((KB / "tasks").glob("T-*.md")):
        text = path.read_text()
        assumed = re.findall(r"^- \[[ x]\] (AC-\d+):[^\n]*\(assumed\)", section(text, "Acceptance criteria"), re.M)
        if not assumed:
            continue
        questions = section(text, "Open questions")
        status = re.search(r"^- Status: ([A-Z-]+)", text, re.M)
        logged = re.search(r"^- Assumptions logged:(.*)$", section(text, "Approval"), re.M)
        for ac in assumed:
            if not re.search(rf"^- {ac} \(assumed\):", questions, re.M):
                errors.append(f"{rel(path)}: {ac} is marked (assumed), and no `- {ac} (assumed): ...` stands under Open questions")
            if status and status.group(1) in ("CONFIRMED", "IN-PROGRESS", "READY-FOR-CHECK", "DONE") and not (
                    logged and re.search(rf"\b{ac} Q-\d{{2,}}\b", logged.group(1))):
                errors.append(f"{rel(path)}: {ac} is marked (assumed), and `- Assumptions logged:` in Approval names no Q-NN for it")


def check_dashes(files: list[Path]) -> None:
    for path in files:
        if path.name == "sent-messages.md":
            continue
        for number, line in enumerate(path.read_text().split("\n"), 1):
            if any(d in line for d in DASHES):
                errors.append(f"{rel(path)}:{number} em or en dash")


def check_ids(files: list[Path]) -> None:
    texts = {path: path.read_text() for path in files}
    for prefix, (ref, definition, homes) in IDS.items():
        defined: set[str] = set()
        for home in homes:
            for path in (KB / home, KB / "archive" / Path(home).name):
                if path.exists():
                    defined |= set(re.findall(definition, path.read_text(), re.M))
        if prefix == "T":  # a new task has a card before its plan row (added at /task Step 4)
            defined |= {p.name[:5] for p in (KB / "tasks").glob("T-[0-9][0-9][0-9]-*.md")}
        if not defined:
            continue
        for path, text in texts.items():
            for number, line in enumerate(text.split("\n"), 1):
                for found in re.findall(ref, line):
                    if found not in defined:
                        errors.append(f"{rel(path)}:{number} {found} is not defined in {' or '.join(homes)}")


def main() -> int:
    if not KB.is_dir():
        print(f"kb lint: no kb folder at {KB}")
        return 1
    files = [p for p in sorted(KB.rglob("*.md")) if "prep" not in p.relative_to(KB).parts]
    for name, allowed in STATUS_TABLES.items():
        for path in (KB / name, KB / "archive" / name):
            if path.exists():
                check_tables(path, allowed)
    for name in CELL_COUNT_ONLY:
        if (KB / name).exists():
            check_tables(KB / name, None)
    check_headers()
    check_statuses_in_entries()
    check_assumptions()
    check_dashes(files)
    check_ids(files)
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
