#!/usr/bin/env python3
"""Mechanical check of the Claude Code setup of this working folder.

Run from anywhere: python3 -I .claude/scripts/setup_check.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.
It only reports: it changes nothing and reads nothing outside this folder (never ~/.claude/).

Checks:
  - `{{PLACEHOLDER}}` tokens left in CLAUDE.md, kb/ and .claude/ (guard_config.json included), and the TEMPLATE
    comment at the top of CLAUDE.md;
  - every skill an agent lists under `skills:` exists in .claude/skills/, and no `skills:` key is empty;
  - .claude/settings.json parses, every permission rule has the form Tool or Tool(content), bypass mode is
    disabled, attribution is off, and no settings file of this folder switches the hooks off;
  - the guard is wired (a PreToolUse hook that runs $CLAUDE_PROJECT_DIR/.claude/hooks/guard.py and turns a
    failure into exit 2), and that exact command answers: a plain command passes, a force push is denied;
  - the guard's own tests pass;
  - the repo-local git identity of every clone in product/ equals CLAUDE.md, section Project;
  - every clone has the local settings that sync_clone_settings.py writes;
  - the result of kb_lint.py.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / ".claude"
PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
# Never scanned: guide/ (the manual and the templates keep their placeholders), README.md, docs/, outbox/, local/,
# product/. KEEP name placeholders without holding any.
KEEP = (".claude/scripts/setup_check.py", ".claude/CHANGELOG.md", ".claude/hooks/test_guard.py")
LATE = {".claude/skills/ui-kit/SKILL.md": "fill it when the team's design system is known, or delete the skill"}
NOTATION = {"{{PLACEHOLDER}}", "{{UPPER_SNAKE}}", "{{LIKE_THIS}}"}
TEXT = {".md", ".json", ".py", ".sh", ".txt", ".yml", ".yaml"}
GUARD = ".claude/hooks/guard.py"
SAMPLES = (("ls -la", ""), ("git push --force origin HEAD", "deny"))

errors, warnings, passed = [], [], []


def rel(path):
    return str(path.relative_to(ROOT))


def check_placeholders():
    files = [ROOT / "CLAUDE.md"] + sorted((ROOT / "kb").rglob("*.md"))
    files += sorted(p for p in CLAUDE.rglob("*") if p.suffix in TEXT and "__pycache__" not in p.parts)
    left = 0
    for path in files:
        if not path.is_file() or rel(path) in KEEP:
            continue
        found = {}
        for number, line in enumerate(path.read_text(errors="replace").split("\n"), 1):
            for token in PLACEHOLDER.findall(line):
                if token not in NOTATION:
                    found.setdefault(token, number)
        if found:
            left += 1
            listing = ", ".join(f"{token} (line {number})" for token, number in found.items())
            note = LATE.get(rel(path))
            (warnings if note else errors).append(
                f"{rel(path)}: {len(found)} placeholders left: {listing}" + (f". Not urgent: {note}" if note else ""))
    if not left:
        passed.append("no placeholder left in CLAUDE.md, kb/ and .claude/")
    claude_md = ROOT / "CLAUDE.md"
    if claude_md.is_file() and "<!-- TEMPLATE" in claude_md.read_text(errors="replace"):
        errors.append("CLAUDE.md: the TEMPLATE comment at the top is still there: delete it once the values are filled")


def check_agent_skills():
    before = len(errors)
    for path in sorted((CLAUDE / "agents").glob("*.md")):
        text = path.read_text(errors="replace")
        head = text.split("---")[1] if text.startswith("---") else ""
        block = re.search(r"^skills:[ \t]*\n((?:[ \t]+-[^\n]*\n?)*)", head, re.M)
        if re.search(r"^skills:", head, re.M) and not (block and block.group(1).strip()):
            errors.append(f"{rel(path)}: the `skills:` key is empty: remove the key")
            continue
        for name in re.findall(r"^[ \t]+-[ \t]*(\S+)", block.group(1) if block else "", re.M):
            if not (CLAUDE / "skills" / name / "SKILL.md").is_file():
                errors.append(f"{rel(path)}: `skills:` lists {name}, and .claude/skills/{name}/SKILL.md does not exist")
    if len(errors) == before:
        passed.append("every skill the agents list exists")


def check_settings():
    try:
        settings = json.loads((CLAUDE / "settings.json").read_text())
    except (OSError, ValueError) as error:
        errors.append(f".claude/settings.json cannot be read: {error}")
        return None
    before = len(errors)
    permissions = settings.get("permissions", {})
    rules = [(kind, rule) for kind in ("allow", "ask", "deny") for rule in permissions.get(kind, [])]
    for kind, rule in rules:
        if not isinstance(rule, str) or not re.fullmatch(r"[A-Za-z_][\w*-]*(\(.+\))?", rule):
            errors.append(f".claude/settings.json: permissions.{kind} holds {rule!r}, not Tool or Tool(content)")
    if permissions.get("disableBypassPermissionsMode") != "disable":
        errors.append('.claude/settings.json: permissions.disableBypassPermissionsMode is not "disable"')
    attribution = settings.get("attribution")
    if not (isinstance(attribution, dict) and attribution.get("commit") == "" and attribution.get("pr") == ""):
        errors.append(".claude/settings.json: attribution is on (commit and pr must be empty strings)")
    for name in ("settings.json", "settings.local.json"):
        try:
            if json.loads((CLAUDE / name).read_text()).get("disableAllHooks"):
                errors.append(f".claude/{name}: disableAllHooks switches the guard off")
        except (OSError, ValueError, AttributeError):
            pass
    command = None
    for group in settings.get("hooks", {}).get("PreToolUse", []):
        for hook in group.get("hooks", []):
            text = str(hook.get("command", ""))
            if f"$CLAUDE_PROJECT_DIR/{GUARD}" in text:
                command = text
                for tool in ("Bash", "Read", "Edit", "Write", "mcp__x"):
                    if not re.fullmatch(group.get("matcher") or ".*", tool) and group.get("matcher") != "*":
                        errors.append(f".claude/settings.json: the guard's matcher does not cover {tool}")
                if not re.search(r"\|\|.*exit 2", text):
                    errors.append(".claude/settings.json: the guard command does not turn a failure into exit 2, so a "
                                  "broken guard would let calls through")
    if command is None:
        errors.append(f".claude/settings.json: no PreToolUse hook runs \"$CLAUDE_PROJECT_DIR/{GUARD}\"")
    if len(errors) == before:
        passed.append(f".claude/settings.json: {len(rules)} permission rules, bypass mode disabled, attribution off, "
                      "guard wired and failing closed")
    return command


def check_guard(command):
    for name in (GUARD, ".claude/hooks/guard_config.json", ".claude/hooks/test_guard.py"):
        if not (ROOT / name).is_file():
            errors.append(f"{name} does not exist")
    if not command:
        return
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT))
    for sample, expected in SAMPLES:
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(ROOT),
                            "permission_mode": "default", "tool_input": {"command": sample}})
        try:
            done = subprocess.run(["/bin/sh", "-c", command], input=event, capture_output=True, text=True,
                                  timeout=30, env=env)
            got = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout.strip() else ""
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
            return errors.append(f"{GUARD}: the hook command cannot run it ({type(error).__name__}: {error})")
        if done.returncode != 0 or got != expected:
            return errors.append(f"{GUARD}: for `{sample}` the hook answered '{got}' with exit code "
                                 f"{done.returncode}, expected '{expected}' with 0. {done.stderr.strip()[:300]}".rstrip())
    passed.append(f"{GUARD}: the hook command runs it (a plain command passes, a force push is denied)")
    done = subprocess.run([sys.executable, "-I", "-B", str(CLAUDE / "hooks" / "test_guard.py")], capture_output=True,
                          text=True)
    last = (done.stdout.strip() or done.stderr.strip() or "test_guard.py printed nothing").split("\n")[-1]
    (passed if done.returncode == 0 else errors).append(last + ("" if done.returncode == 0 else
                                                        ". The list: python3 -I .claude/hooks/test_guard.py"))


def check_clones():
    product = ROOT / "product"
    clones = sorted(p for p in product.iterdir() if (p / ".git").is_dir()) if product.is_dir() else []
    if not clones:
        return passed.append("product/ holds no clone yet: identity and clone settings are not checked")
    claude_md = ROOT / "CLAUDE.md"
    row = re.search(r"^\|\s*Git identity[^|]*\|(.+)\|\s*$", claude_md.read_text() if claude_md.is_file() else "", re.M)
    if not row:
        errors.append("CLAUDE.md: the Project table has no `Git identity` row of the form `name, email`")
    elif not PLACEHOLDER.search(row.group(1)):
        name, _, email = row.group(1).rpartition(",")
        for clone in clones:
            for key, want in (("user.name", name.strip(" `")), ("user.email", email.strip(" `"))):
                done = subprocess.run(["git", "-C", str(clone), "config", "--local", "--get", key],
                                      capture_output=True, text=True)
                if done.stdout.strip() != want:
                    have = done.stdout.strip() or "not set"
                    errors.append(f"product/{clone.name}: the repo-local git {key} is '{have}', CLAUDE.md says '{want}'")
    spec = importlib.util.spec_from_file_location("sync_clone_settings", CLAUDE / "scripts" / "sync_clone_settings.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    found = sync.check()
    for line in found:
        errors.append(f"clone settings: {line} (run python3 -I .claude/scripts/sync_clone_settings.py)")
    if not found:
        passed.append(f"{len(clones)} clones carry this folder's limits in their local settings")


def check_kb_lint():
    done = subprocess.run([sys.executable, "-I", "-B", str(CLAUDE / "scripts" / "kb_lint.py")], capture_output=True,
                          text=True)
    last = (done.stdout.strip() or done.stderr.strip() or "kb_lint.py printed nothing").split("\n")[-1]
    if done.returncode != 0:
        errors.append(f"{last}. The list: python3 -I .claude/scripts/kb_lint.py")
    elif last != "kb lint: clean":
        warnings.append(f"{last}. The list: python3 -I .claude/scripts/kb_lint.py")
    else:
        passed.append(last)


def main():
    check_placeholders()
    check_agent_skills()
    check_guard(check_settings())
    check_clones()
    check_kb_lint()
    for label, lines in (("ERROR", errors), ("WARN ", warnings), ("OK   ", passed)):
        for line in lines:
            print(label, line)
    print(f"setup check: {len(errors)} errors, {len(warnings)} warnings" if errors or warnings else "setup check: clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
