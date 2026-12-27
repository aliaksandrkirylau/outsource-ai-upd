#!/usr/bin/env python3
"""Mechanical check of the Claude Code setup of this working folder.

Run from anywhere: sh .claude/scripts/py.sh .claude/scripts/setup_check.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.
It only reports: it changes nothing and reads nothing outside this folder (never ~/.claude/).

Checks:
  - `{{PLACEHOLDER}}` tokens and `<!-- TEMPLATE` comments left in CLAUDE.md, the filled files of kb/ and .claude/
    (left out on purpose: KEEP and the templates kb/*.template.md); nothing of product/ is read;
  - every .claude/agents/*.md has a frontmatter with a description and the name of its file;
  - every skill an agent lists under `skills:` exists in .claude/skills/, and no `skills:` key is empty;
  - .claude/settings.json parses, every permission rule has the form Tool or Tool(content), bypass mode is
    disabled, attribution is off, and no settings file of this folder switches the hooks off;
  - the commit check is wired for Bash and PowerShell, every hook file the settings name exists, and the hook,
    run through sh exactly as the settings wire it, lets a plain command pass and denies a commit with an AI trailer;
  - .claude/scripts/py.sh finds a working Python, and no .sh file of this setup holds a CR;
  - git has a name and an email for the commits;
  - when a project is connected: the card names a branch and a known push rule, and product/ is a repository;
  - when this folder is a git repository: it ignores product/, local/ and the filled files of kb/.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# product/, or the folder around this one when this setup stands inside the project (lane.py link writes local/inside)
PRODUCT = ROOT.parent if (ROOT / "local" / "inside").is_file() else ROOT / "product"
CLAUDE = ROOT / ".claude"
sys.dont_write_bytecode = True
sys.path.insert(0, str(CLAUDE / "scripts"))
from checks import find_sh  # noqa: E402

WRAPPER = ".claude/hooks/run_commit_check.sh"
PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
# Placeholders are looked for in CLAUDE.md, the filled files of kb/ and .claude/ only. Never scanned: guide/,
# README.md, local/, product/ (the project is the user's: nothing in it is this setup's to judge).
KEEP = (".claude/scripts/setup_check.py", ".claude/CHANGELOG.md")  # they name placeholders, they hold none
LATE: dict[str, str] = {}
TEMPLATE_COMMENT = re.compile(r"<!--\s*TEMPLATE\b")
NOTATION = {"{{PLACEHOLDER}}", "{{UPPER_SNAKE}}", "{{LIKE_THIS}}"}
TEXT = {".md", ".json", ".py", ".sh", ".txt", ".yml", ".yaml"}
MARKED = "git commit -m 'Add a file' -m 'Co-Authored-By: Claude <noreply@anthropic.com>'"
# (tool, command, expected decision of the commit check; "" is no output)
SAMPLES = (("Bash", "ls -la", ""), ("Bash", MARKED, "deny"), ("PowerShell", MARKED, "deny"))

errors: list[str] = []
warnings: list[str] = []
passed: list[str] = []


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def setup_files() -> list[Path]:
    """The files of .claude/ without generated ones and without the linked worktrees Claude Code keeps there."""
    return sorted(p for p in CLAUDE.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.relative_to(CLAUDE).parts[0] != "worktrees")


def shell(command: str, event: str = "") -> subprocess.CompletedProcess:
    """Run a command line through sh the way Claude Code runs a hook."""
    sh = find_sh()
    if not sh:
        return subprocess.CompletedProcess(command, 127, "", "no sh found (on Windows: install Git for Windows)")
    try:
        return subprocess.run([sh, "-c", command], input=event, capture_output=True, encoding="utf-8", errors="replace",
                              cwd=str(ROOT), env=dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT)), timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 126, "", f"{type(error).__name__}: {error}")


def check_placeholders() -> None:
    files = [ROOT / "CLAUDE.md"] + sorted(p for p in (ROOT / "kb").rglob("*.md") if not p.name.endswith(".template.md"))
    files += [p for p in setup_files() if p.suffix in TEXT]
    left = 0
    for path in files:
        if not path.is_file() or rel(path) in KEEP:
            continue
        found: dict[str, int] = {}
        comment = 0
        for number, line in enumerate(read(path).split("\n"), 1):
            for token in PLACEHOLDER.findall(line):
                if token not in NOTATION:
                    found.setdefault(token, number)
            if not comment and TEMPLATE_COMMENT.search(line):
                comment = number
        note = LATE.get(rel(path))
        report = warnings if note else errors
        tail = f". Not urgent: {note}" if note else ""
        if found:
            left += 1
            listing = ", ".join(f"{token} (line {number})" for token, number in found.items())
            report.append(f"{rel(path)}: {len(found)} placeholders left: {listing}{tail}")
        if comment:
            left += 1
            report.append(f"{rel(path)}: the TEMPLATE comment at line {comment} is still there: delete it once the file is filled{tail}")
    if not left:
        passed.append("no placeholder and no TEMPLATE comment left in CLAUDE.md, the filled files of kb/ and .claude/")


def check_agents() -> None:
    before = len(errors)
    for path in sorted((CLAUDE / "agents").glob("*.md")):
        front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", read(path), re.S | re.M)
        if not front:
            errors.append(f"{rel(path)}: no frontmatter between two `---` lines at the top: Claude Code does not load this agent")
            continue
        head = front.group(1)
        name = re.search(r"^name:[ \t]*(.*?)[ \t]*$", head, re.M)
        if not name or name.group(1).strip("'\"") != path.stem:
            errors.append(f"{rel(path)}: `name:` is '{name.group(1) if name else ''}', the file name says '{path.stem}'")
        if not re.search(r"^description:[ \t]*(?:[>|][+-]?[ \t]*\n[ \t]+\S|[^\s>|])", head, re.M):
            errors.append(f"{rel(path)}: no `description:` in the frontmatter")
        block = re.search(r"^skills:[ \t]*\n((?:[ \t]+-[^\n]*\n?)*)", head, re.M)
        if re.search(r"^skills:", head, re.M) and not (block and block.group(1).strip()):
            errors.append(f"{rel(path)}: the `skills:` key is empty: remove the key")
            continue
        for name in re.findall(r"^[ \t]+-[ \t]*(\S+)", block.group(1) if block else "", re.M):
            if not (CLAUDE / "skills" / name / "SKILL.md").is_file():
                errors.append(f"{rel(path)}: `skills:` lists {name}, and .claude/skills/{name}/SKILL.md does not exist")
    if len(errors) == before:
        passed.append("every agent has its name and a description, every skill the agents list exists")


def check_settings() -> tuple[list[Path], str]:
    """Check .claude/settings.json; return the hook files it names and the command of the commit check."""
    try:
        settings = json.loads((CLAUDE / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        errors.append(f".claude/settings.json cannot be read: {error}")
        return [], ""
    before = len(errors)
    permissions = settings.get("permissions", {})
    rules = [(kind, rule) for kind in ("allow", "ask", "deny") for rule in permissions.get(kind, [])]
    for kind, rule in rules:
        if not isinstance(rule, str) or not re.fullmatch(r"[A-Za-z_][\w*-]*(\(.+\))?", rule):
            errors.append(f".claude/settings.json: permissions.{kind} holds {rule!r}, which is not Tool or Tool(content)")
    if permissions.get("disableBypassPermissionsMode") != "disable":
        errors.append('.claude/settings.json: permissions.disableBypassPermissionsMode is not "disable"')
    attribution = settings.get("attribution")
    if attribution is not False and not (
            isinstance(attribution, dict) and attribution.get("commit") == "" and attribution.get("pr") == ""):
        errors.append(".claude/settings.json: attribution is on (commit and pr must be empty strings)")
    for name in ("settings.json", "settings.local.json"):
        try:
            if json.loads((CLAUDE / name).read_text(encoding="utf-8")).get("disableAllHooks"):
                errors.append(f".claude/{name}: disableAllHooks switches the commit check off")
        except (OSError, ValueError, AttributeError):
            pass
    files, wired = [], ""
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for hook in group.get("hooks", []):
                text = " ".join([str(hook.get("command", ""))] + [str(a) for a in hook.get("args", [])])
                for name in re.findall(r"\$\{?CLAUDE_PROJECT_DIR\}?/([\w./-]+)", text):
                    files.append(ROOT / name)
                    matcher = str(group.get("matcher", "*"))
                    if name == WRAPPER and event == "PreToolUse" and (
                            matcher in ("*", "") or {"Bash", "PowerShell"} <= set(re.split(r"[|,\s]+", matcher))):
                        wired = text
    if not wired:
        errors.append(".claude/settings.json: the commit check is not wired (a PreToolUse hook with the matcher "
                      f"Bash|PowerShell that runs $CLAUDE_PROJECT_DIR/{WRAPPER})")
    if len(errors) == before:
        passed.append(f".claude/settings.json: {len(rules)} permission rules, bypass mode disabled, attribution off, commit check wired")
    return files, wired


def check_hooks(files: list[Path], command: str) -> None:
    for path in dict.fromkeys(files):
        if not path.is_file():
            errors.append(f"{rel(path)}: a hook in .claude/settings.json runs this file, and it does not exist")
    if not command:
        return  # reported as not wired already
    before = len(errors)
    for tool, line, expected in SAMPLES:
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(ROOT), "tool_input": {"command": line}})
        done = shell(command, event)
        try:
            got = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout.strip() else ""
        except (ValueError, KeyError, TypeError):
            got = done.stdout.strip()[:80]
        if done.returncode != 0 or got != expected:
            errors.append(f".claude/settings.json: the commit check as wired answered '{got}' with exit code {done.returncode} to "
                          f"`{line[:40]}` ({tool}), expected '{expected}' with 0. {done.stderr.strip()[:300]}".rstrip())
    if len(errors) == before:
        passed.append("the commit check runs as wired (a plain command passes, a commit with an AI trailer is denied, in Bash and PowerShell)")


def check_shell_files() -> None:
    before = len(errors)
    files = [path for path in setup_files() if path.suffix == ".sh"]
    for path in files:
        if b"\r" in path.read_bytes():
            errors.append(f"{rel(path)}: Windows line ends (CR): sh cannot run it, save it with LF")
    done = shell("sh .claude/scripts/py.sh -c 'import sys; print(sys.version.split()[0], sys.executable)'")
    if done.returncode != 0:
        errors.append(f".claude/scripts/py.sh: exit code {done.returncode}. {done.stderr.strip()[:300]}")
    if len(errors) == before:
        passed.append(f"{len(files)} shell files have LF line ends; py.sh uses Python {done.stdout.strip()}")


def check_identity() -> None:
    where = PRODUCT if (PRODUCT / ".git").exists() else ROOT
    for key in ("user.name", "user.email"):
        done = subprocess.run(["git", "-C", str(where), "config", "--get", key], capture_output=True)
        if not done.stdout.strip():
            errors.append(f"git {key} is not set: commits would fail. Set it once in a terminal: git config --global {key} \"...\"")
            return
    passed.append("git has a name and an email for the commits")


def check_card() -> None:
    card = ROOT / "kb" / "project.md"
    if not card.is_file():
        passed.append("no project connected yet: /connect <link or path>")
        return
    text, before = read(card), len(errors)

    def field(label: str) -> str:
        found = re.search(rf"^- {label}:[ \t]*(.*)$", text, re.M)
        value = found.group(1).strip() if found else ""
        return "" if "<" in value else value

    if not field("Branch"):
        errors.append("kb/project.md: `- Branch:` is not filled: lane.py does not know where the work goes")
    if field("Push").split(" ")[0] not in ("working", "none", "separate"):
        errors.append("kb/project.md: `- Push:` is not working, none or separate")
    if not (PRODUCT / ".git").exists():
        errors.append("kb/project.md is there and product/ is no repository: connect the project again (/connect)")
    if not field("Confirmed"):
        warnings.append("kb/project.md: the working rules are not confirmed yet, no task can start: /connect ends with the yes")
    if len(errors) == before:
        passed.append(f"kb/project.md: branch {field('Branch')}, push {field('Push')}")


def check_wrapper() -> None:
    top = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"], capture_output=True, encoding="utf-8", errors="replace")
    if (ROOT / "local" / "inside").is_file():  # this folder stands inside the project: its git must not see it
        probe = subprocess.run(["git", "-C", str(PRODUCT), "check-ignore", "-q", f"{ROOT.name}/CLAUDE.md"], capture_output=True)
        if top.returncode == 0 and Path(top.stdout.strip()).resolve() == ROOT:
            errors.append(f"this folder stands inside the project and is a git repository of its own: delete {ROOT.name}/.git")
        elif probe.returncode != 0:
            errors.append(f"the project's git sees this folder: the line /{ROOT.name}/ is missing in its .git/info/exclude "
                          "(add that line; the file is local to the repository and never committed)")
        else:
            passed.append(f"this folder stands inside the project, and the project's git does not see {ROOT.name}/")
        return
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != ROOT:
        passed.append("this folder is no git repository of its own")
        return
    open_names = [name for name in ("product/x", "local/x", "kb/project.md", "kb/map.md", "kb/tasks.md")
                  if subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", name]).returncode != 0]
    if open_names:
        errors.append(f".gitignore: the git of this folder does not ignore {', '.join(open_names)}: the project and what is known about it would be committed here")
    else:
        passed.append("the git of this folder ignores product/, local/ and the filled files of kb/")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    check_placeholders()
    check_agents()
    check_hooks(*check_settings())
    check_shell_files()
    check_identity()
    check_card()
    check_wrapper()
    for label, lines in (("ERROR", errors), ("WARN ", warnings), ("OK   ", passed)):
        for line in lines:
            print(label, line)
    print(f"setup check: {len(errors)} errors, {len(warnings)} warnings" if errors or warnings else "setup check: clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
