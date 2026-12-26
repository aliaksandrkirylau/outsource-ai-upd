#!/usr/bin/env python3
"""Print named sections of a knowledge base file, so that an agent reads what its role needs
instead of the whole file.

  sh .claude/scripts/py.sh .claude/scripts/kb_section.py kb/architecture.md                   lists the sections with their sizes
  sh .claude/scripts/py.sh .claude/scripts/kb_section.py kb/architecture.md Components "Where it runs"
  sh .claude/scripts/py.sh .claude/scripts/kb_section.py kb/tasks/T-007-<slug>.md Card "Test protocol"

A section is a `## ` heading and everything up to the next one; a name matches the start of the heading,
whatever the case. The text before the first heading (title, header lines) is always printed first.
Reads only Markdown files under kb/. Exit code 1 when the file or a section is not found.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KB = (ROOT / "kb").resolve()


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    if len(argv) < 2:
        print(__doc__.strip())
        return 1
    path = Path(argv[1])
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if KB not in path.parents or path.suffix != ".md" or not path.is_file():
        print(f"kb_section: '{argv[1]}' is not a Markdown file under kb/")
        return 1
    head: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    in_code = False
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        if line.startswith("```"):
            in_code = not in_code
        if line.startswith("## ") and not in_code:
            sections.append((line[3:].strip(), [line]))
        elif sections:
            sections[-1][1].append(line)
        else:
            head.append(line)
    if len(argv) == 2:
        for name, lines in sections:
            print(f"{sum(len(line) + 1 for line in lines):7d}  {name}")
        return 0
    missing = [want for want in argv[2:] if not any(name.casefold().startswith(want.casefold()) for name, _ in sections)]
    if missing:
        print(f"kb_section: no section {missing} in {argv[1]}. It has: {', '.join(name for name, _ in sections)}")
        return 1
    print("\n".join(head).rstrip())
    for name, lines in sections:
        if any(name.casefold().startswith(want.casefold()) for want in argv[2:]):
            print()
            print("\n".join(lines).rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
