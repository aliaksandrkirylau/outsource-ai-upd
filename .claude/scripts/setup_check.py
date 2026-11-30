#!/usr/bin/env python3
"""Mechanical check of the Claude Code setup of this working folder.

Run from anywhere: python3 -I .claude/scripts/setup_check.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.
It only reports: it changes nothing and reads nothing outside this folder (never ~/.claude/).

Checks:
  - `{{PLACEHOLDER}}` tokens and `<!-- TEMPLATE` comments left in CLAUDE.md, kb/, .claude/ and product/CLAUDE.md
    (left out on purpose: KEEP; filled later, reported as a warning: LATE);
  - every skill an agent lists under `skills:` exists in .claude/skills/, and no `skills:` key is empty;
  - .claude/settings.json parses, every permission rule has the form Tool or Tool(content), bypass mode is
    disabled, attribution is off, and no settings file of this folder switches the hooks off;
  - the commit check is wired, every hook file the settings name exists, and python3 runs the commit
    check: a plain command passes without output, a commit with an AI trailer is denied;
  - the repo-local git identity of product/ equals CLAUDE.md, section Project (when product/ is a repository);
  - the result of kb_lint.py.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / ".claude"
PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
# Placeholders are looked for in CLAUDE.md, kb/, .claude/ and product/CLAUDE.md only. Never scanned: guide/ (the
# manual, the template of the product's CLAUDE.md and the stack packs keep their placeholders), README.md, docs/,
# outbox/, local/, the rest of product/.
KEEP = (".claude/scripts/setup_check.py", ".claude/CHANGELOG.md")  # they name placeholders, they hold none
LATE = {
    ".claude/skills/ui-kit/SKILL.md": "fill it when the customer's design system arrives, or delete the skill",
    "kb/overview.md": "filled from the customer's documents (/process-meeting); an unknown value is `unknown (Q-NN)`",
    "kb/delivery-plan.md": "filled when the plan is built, before the first /task",
}
TEMPLATE_COMMENT = re.compile(r"<!--\s*TEMPLATE\b")
NOTATION = {"{{PLACEHOLDER}}", "{{UPPER_SNAKE}}", "{{LIKE_THIS}}"}
TEXT = {".md", ".json", ".py", ".sh", ".txt", ".yml", ".yaml"}
SAMPLES = (  # (command, expected decision of the commit check; "" is no output)
    ("ls -la", ""),
    ("git commit -m 'Add a file' -m 'Co-Authored-By: Claude <noreply@anthropic.com>'", "deny"),
)

errors: list[str] = []
warnings: list[str] = []
passed: list[str] = []


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def check_placeholders() -> None:
    files = [ROOT / "CLAUDE.md", ROOT / "product" / "CLAUDE.md"] + sorted((ROOT / "kb").rglob("*.md"))
    files += sorted(p for p in CLAUDE.rglob("*") if p.suffix in TEXT and "__pycache__" not in p.parts)
    left = 0
    for path in files:
        if not path.is_file() or rel(path) in KEEP:
            continue
        found: dict[str, int] = {}
        comment = 0
        for number, line in enumerate(path.read_text(errors="replace").split("\n"), 1):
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
        passed.append("no placeholder and no TEMPLATE comment left in CLAUDE.md, kb/, .claude/ and product/CLAUDE.md")


def check_agent_skills() -> None:
    before = len(errors)
    for path in sorted((CLAUDE / "agents").glob("*.md")):
        head = path.read_text().split("---")[1] if path.read_text().startswith("---") else ""
        block = re.search(r"^skills:[ \t]*\n((?:[ \t]+-[^\n]*\n?)*)", head, re.M)
        if re.search(r"^skills:", head, re.M) and not (block and block.group(1).strip()):
            errors.append(f"{rel(path)}: the `skills:` key is empty: remove the key")
            continue
        for name in re.findall(r"^[ \t]+-[ \t]*(\S+)", block.group(1) if block else "", re.M):
            if not (CLAUDE / "skills" / name / "SKILL.md").is_file():
                errors.append(f"{rel(path)}: `skills:` lists {name}, and .claude/skills/{name}/SKILL.md does not exist")
    if len(errors) == before:
        passed.append("every skill the agents list exists")


def check_settings() -> list[Path]:
    """Check .claude/settings.json and return the hook files it names."""
    try:
        settings = json.loads((CLAUDE / "settings.json").read_text())
    except (OSError, ValueError) as error:
        errors.append(f".claude/settings.json cannot be read: {error}")
        return []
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
            if json.loads((CLAUDE / name).read_text()).get("disableAllHooks"):
                errors.append(f".claude/{name}: disableAllHooks switches the commit check off")
        except (OSError, ValueError, AttributeError):
            pass
    files, wired = [], False
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for hook in group.get("hooks", []):
                text = " ".join([str(hook.get("command", ""))] + [str(a) for a in hook.get("args", [])])
                for name in re.findall(r"\$\{?CLAUDE_PROJECT_DIR\}?/([\w./-]+)", text):
                    files.append(ROOT / name)
                    wired = wired or (name == ".claude/hooks/commit_check.py" and event == "PreToolUse"
                                      and group.get("matcher", "*") in ("Bash", "*", ""))
    if not wired:
        errors.append(".claude/settings.json: the commit check is not wired (a PreToolUse hook on Bash that runs "
                      "$CLAUDE_PROJECT_DIR/.claude/hooks/commit_check.py)")
    if len(errors) == before:
        passed.append(f".claude/settings.json: {len(rules)} permission rules, bypass mode disabled, attribution off, commit check wired")
    return files


def check_hooks(files: list[Path]) -> None:
    for path in dict.fromkeys(files):
        if not path.is_file():
            errors.append(f"{rel(path)}: a hook in .claude/settings.json runs this file, and it does not exist")
        elif path.name == "commit_check.py":
            for command, expected in SAMPLES:
                event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(ROOT),
                                    "tool_input": {"command": command}})
                try:
                    done = subprocess.run(["python3", "-I", "-B", str(path)], input=event, capture_output=True, text=True, timeout=30)
                    got = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout.strip() else ""
                except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
                    errors.append(f"{rel(path)}: python3 cannot run it ({type(error).__name__}: {error})")
                    return
                if done.returncode != 0 or got != expected:
                    errors.append(f"{rel(path)}: for `{command[:40]}` it answered '{got}' with exit code {done.returncode}, "
                                  f"expected '{expected}' with 0. {done.stderr.strip()[:200]}".rstrip())
                    return
            passed.append(f"{rel(path)}: python3 runs it (a plain command passes, a commit with an AI trailer is denied)")


def check_identity() -> None:
    product = ROOT / "product"
    if not (product / ".git").exists():
        passed.append("product/ is not a repository yet: its git identity is not checked")
        return
    claude_md = ROOT / "CLAUDE.md"
    row = re.search(r"^\|\s*Git identity[^|]*\|(.+)\|\s*$", claude_md.read_text() if claude_md.is_file() else "", re.M)
    if not row:
        errors.append("CLAUDE.md: the Project table has no `Git identity` row of the form `name, email`")
        return
    if PLACEHOLDER.search(row.group(1)):
        return  # reported as a placeholder already
    name, _, email = row.group(1).rpartition(",")
    before = len(errors)
    for key, want in (("user.name", name.strip(" `")), ("user.email", email.strip(" `"))):
        done = subprocess.run(["git", "-C", str(product), "config", "--local", "--get", key], capture_output=True, text=True)
        have = done.stdout.strip()
        if have != want:
            errors.append(f"product/: the repo-local git {key} is '{have or 'not set'}', CLAUDE.md Project says '{want}'")
    if len(errors) == before:
        passed.append("product/: the repo-local git identity equals CLAUDE.md Project")


def check_kb_lint() -> None:
    done = subprocess.run([sys.executable, "-I", "-B", str(CLAUDE / "scripts" / "kb_lint.py")], capture_output=True, text=True)
    last = (done.stdout.strip() or done.stderr.strip() or "kb_lint.py printed nothing").split("\n")[-1]
    if done.returncode != 0:
        errors.append(f"{last}. The list: python3 -I .claude/scripts/kb_lint.py")
    elif last != "kb lint: clean":
        warnings.append(f"{last}. The list: python3 -I .claude/scripts/kb_lint.py")
    else:
        passed.append(last)


def main() -> int:
    check_placeholders()
    check_agent_skills()
    check_hooks(check_settings())
    check_identity()
    check_kb_lint()
    for label, lines in (("ERROR", errors), ("WARN ", warnings), ("OK   ", passed)):
        for line in lines:
            print(label, line)
    print(f"setup check: {len(errors)} errors, {len(warnings)} warnings" if errors or warnings else "setup check: clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
