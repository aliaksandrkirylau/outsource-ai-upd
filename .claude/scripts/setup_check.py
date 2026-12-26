#!/usr/bin/env python3
"""Mechanical check of the Claude Code setup of this working folder.

Run from anywhere: sh .claude/scripts/py.sh .claude/scripts/setup_check.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.
It only reports: it changes nothing and reads nothing outside this folder (never ~/.claude/).

Checks:
  - `{{PLACEHOLDER}}` tokens left in CLAUDE.md, kb/ and .claude/ (guard_config.json included), and the TEMPLATE
    comment at the top of CLAUDE.md;
  - every .claude/agents/*.md has a frontmatter with a description and the name of its file;
  - every skill an agent lists under `skills:` exists in .claude/skills/, and no `skills:` key is empty;
  - .claude/settings.json parses, every permission rule has the form Tool or Tool(content), bypass mode is
    disabled, attribution is off, and no settings file of this folder switches the hooks off;
  - the guard is wired (a PreToolUse hook that runs $CLAUDE_PROJECT_DIR/.claude/hooks/guard.py through py.sh and
    turns a failure into exit 2), and that exact command answers: a plain command passes, a force push is denied;
  - .claude/scripts/py.sh finds a working Python, and no .sh file of this setup holds a CR;
  - the guard's own tests pass;
  - the repo-local git identity of every clone in product/ equals CLAUDE.md, section Project;
  - every clone has the local settings that sync_clone_settings.py writes;
  - the result of kb_lint.py.
"""
import importlib.util
import json
import os
import re
import shutil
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
GUARD, LAUNCHER = ".claude/hooks/guard.py", ".claude/scripts/py.sh"
SAMPLES = (("Bash", "ls -la", ""), ("Bash", "git push --force origin HEAD", "deny"),
           ("PowerShell", "if ($true) { git push --force origin HEAD }", "deny"))

errors, warnings, passed = [], [], []


def rel(path):
    return path.relative_to(ROOT).as_posix()


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def setup_files():
    """The files of .claude/ without generated ones and without the worktrees Claude Code may keep there."""
    return sorted(p for p in CLAUDE.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.relative_to(CLAUDE).parts[0] != "worktrees")


def shell(command, event=""):
    """Run a command line through sh the way Claude Code runs a hook; sh is also looked for beside git."""
    found, git = shutil.which("sh"), shutil.which("git")
    near = [p / name for p in Path(git).resolve().parents for name in ("bin/sh.exe", "usr/bin/sh.exe")] if git else []
    sh = found or next((str(p) for p in near if p.is_file()), None)
    if not sh:
        return subprocess.CompletedProcess(command, 127, "", "no sh found (on Windows: install Git for Windows)")
    try:
        return subprocess.run([sh, "-c", command], input=event, capture_output=True, encoding="utf-8", errors="replace",
                              cwd=str(ROOT), env=dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT)), timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 126, "", f"{type(error).__name__}: {error}")


def check_placeholders():
    files = [ROOT / "CLAUDE.md"] + sorted((ROOT / "kb").rglob("*.md"))
    files += [p for p in setup_files() if p.suffix in TEXT]
    left = 0
    for path in files:
        if not path.is_file() or rel(path) in KEEP:
            continue
        found = {}
        for number, line in enumerate(read(path).split("\n"), 1):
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
    if claude_md.is_file() and "<!-- TEMPLATE" in read(claude_md):
        errors.append("CLAUDE.md: the TEMPLATE comment at the top is still there: delete it once the values are filled")


def check_agents():
    before = len(errors)
    for path in sorted((CLAUDE / "agents").glob("*.md")):
        front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", read(path), re.S | re.M)
        if not front:
            errors.append(f"{rel(path)}: no frontmatter between two `---` lines at the top: Claude Code does not load "
                          "this agent")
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


def check_settings():
    try:
        settings = json.loads((CLAUDE / "settings.json").read_text(encoding="utf-8"))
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
            if json.loads((CLAUDE / name).read_text(encoding="utf-8")).get("disableAllHooks"):
                errors.append(f".claude/{name}: disableAllHooks switches the guard off")
        except (OSError, ValueError, AttributeError):
            pass
    command = None
    for group in settings.get("hooks", {}).get("PreToolUse", []):
        for hook in group.get("hooks", []):
            text = str(hook.get("command", ""))
            if f"$CLAUDE_PROJECT_DIR/{GUARD}" in text:
                command = text
                for tool in ("Bash", "PowerShell", "Read", "Edit", "Write", "mcp__x"):
                    if not re.fullmatch(group.get("matcher") or ".*", tool) and group.get("matcher") != "*":
                        errors.append(f".claude/settings.json: the guard's matcher does not cover {tool}")
                if f"$CLAUDE_PROJECT_DIR/{LAUNCHER}" not in text:
                    errors.append(f".claude/settings.json: the guard is not started through {LAUNCHER}: a bare python3 is "
                                  "often a stub on Windows")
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
    for name in (GUARD, ".claude/hooks/powershell.py", ".claude/hooks/guard_config.json", ".claude/hooks/test_guard.py"):
        if not (ROOT / name).is_file():
            errors.append(f"{name} does not exist")
    if not command:
        return
    for tool, sample, expected in SAMPLES:
        event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(ROOT),
                            "permission_mode": "default", "tool_input": {"command": sample}})
        done = shell(command, event)
        try:
            got = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout.strip() else ""
        except (ValueError, KeyError, TypeError):
            got = done.stdout.strip()[:80]
        if done.returncode != 0 or got != expected:
            return errors.append(f"{GUARD}: for `{sample}` ({tool}) the hook answered '{got}' with exit code "
                                 f"{done.returncode}, expected '{expected}' with 0. {done.stderr.strip()[:300]}".rstrip())
    passed.append(f"{GUARD}: the hook command runs it (a plain command passes, a force push is denied)")
    done = subprocess.run([sys.executable, "-I", "-B", str(CLAUDE / "hooks" / "test_guard.py")], capture_output=True,
                          encoding="utf-8", errors="replace")
    last = (done.stdout.strip() or done.stderr.strip() or "test_guard.py printed nothing").split("\n")[-1]
    (passed if done.returncode == 0 else errors).append(last + ("" if done.returncode == 0 else
                                                        ". The list: sh .claude/scripts/py.sh .claude/hooks/test_guard.py"))


def check_shell_files():
    before = len(errors)
    files = [path for path in setup_files() if path.suffix == ".sh"]
    for path in files:
        if b"\r" in path.read_bytes():
            errors.append(f"{rel(path)}: Windows line ends (CR): sh cannot run it, save it with LF")
    done = shell(f"sh {LAUNCHER} -c 'import sys; print(sys.version.split()[0], sys.executable)'")
    if done.returncode != 0:
        errors.append(f"{LAUNCHER}: exit code {done.returncode}. {done.stderr.strip()[:300]}")
    if len(errors) == before:
        passed.append(f"{len(files)} shell files have LF line ends; py.sh uses Python {done.stdout.strip()}")


def check_clones():
    product = ROOT / "product"
    clones = sorted(p for p in product.iterdir() if (p / ".git").is_dir()) if product.is_dir() else []
    if not clones:
        return passed.append("product/ holds no clone yet: identity and clone settings are not checked")
    claude_md = ROOT / "CLAUDE.md"
    row = re.search(r"^\|\s*Git identity[^|]*\|(.+)\|\s*$", read(claude_md) if claude_md.is_file() else "", re.M)
    if not row:
        errors.append("CLAUDE.md: the Project table has no `Git identity` row of the form `name, email`")
    elif not PLACEHOLDER.search(row.group(1)):
        name, _, email = row.group(1).rpartition(",")
        for clone in clones:
            for key, want in (("user.name", name.strip(" `")), ("user.email", email.strip(" `"))):
                done = subprocess.run(["git", "-C", str(clone), "config", "--local", "--get", key],
                                      capture_output=True, encoding="utf-8", errors="replace")
                if done.stdout.strip() != want:
                    have = done.stdout.strip() or "not set"
                    errors.append(f"product/{clone.name}: the repo-local git {key} is '{have}', CLAUDE.md says '{want}'")
    spec = importlib.util.spec_from_file_location("sync_clone_settings", CLAUDE / "scripts" / "sync_clone_settings.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    found = sync.check()
    for line in found:
        errors.append(f"clone settings: {line} (run sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py)")
    if not found:
        passed.append(f"{len(clones)} clones carry this folder's limits in their local settings")


def check_kb_lint():
    done = subprocess.run([sys.executable, "-I", "-B", str(CLAUDE / "scripts" / "kb_lint.py")], capture_output=True,
                          encoding="utf-8", errors="replace")
    last = (done.stdout.strip() or done.stderr.strip() or "kb_lint.py printed nothing").split("\n")[-1]
    if done.returncode != 0:
        errors.append(f"{last}. The list: sh .claude/scripts/py.sh .claude/scripts/kb_lint.py")
    elif last != "kb lint: clean":
        warnings.append(f"{last}. The list: sh .claude/scripts/py.sh .claude/scripts/kb_lint.py")
    else:
        passed.append(last)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    check_placeholders()
    check_agents()
    check_shell_files()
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
