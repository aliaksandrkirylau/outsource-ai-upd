#!/usr/bin/env python3
"""Give a session started inside a team clone the limits of this working folder.

Claude Code reads project settings only from the folder a session starts in, so a session started in
`product/<repo>/` loads neither this folder's `.claude/settings.json` nor its guard. This script writes into
`product/<repo>/.claude/settings.local.json` (untracked; where the clone does not ignore it, its path goes into
the clone's `.git/info/exclude`): the deny and ask lists, the bypass switch, the attribution setting and the
guard hook, with the absolute path of this folder (`$CLAUDE_PROJECT_DIR` would name the clone), written with
forward slashes: sh and Python take them on Windows too.
Rules anchored at this folder (`Edit(/docs/**)` and the like) are left out; `Edit(/product/**/X)` becomes
`Edit(/X)` and `Edit(/**/X)`. Allow rules are never copied; other keys of an existing file stay.

  sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py           write the file of every clone
  sh .claude/scripts/py.sh .claude/scripts/sync_clone_settings.py --check   report only; exit code 1 when a clone is out of sync
Run it again after every change of .claude/settings.json and after a new clone.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".claude" / "settings.json"
LOCAL = ".claude/settings.local.json"


def clones():
    product = ROOT / "product"
    return sorted(p for p in product.iterdir() if (p / ".git").is_dir()) if product.is_dir() else []


def for_clone(rule):
    match = re.fullmatch(r"Edit\(/product/\*\*/(.+)\)", rule)
    if match:
        return [f"Edit(/{match.group(1)})", f"Edit(/**/{match.group(1)})"]
    if re.search(r"\(/[^/]", rule) or "docs/" in rule:
        return []  # anchored at this working folder
    return [rule]


def is_guard(entry):
    return any("hooks/guard.py" in str(hook.get("command", "")) for hook in entry.get("hooks", []))


def wanted():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    permissions = source.get("permissions", {})
    hooks = source.get("hooks", {}).get("PreToolUse", [])
    folder = re.sub(r'(["$`\\])', r"\\\1", ROOT.as_posix())  # the command holds it inside double quotes
    for hook in [hook for entry in hooks for hook in entry.get("hooks", []) if "command" in hook]:
        hook["command"] = hook["command"].replace("$CLAUDE_PROJECT_DIR", folder)
    return {
        "deny": [new for rule in permissions.get("deny", []) for new in for_clone(rule)],
        "ask": [new for rule in permissions.get("ask", []) for new in for_clone(rule)],
        "bypass": permissions.get("disableBypassPermissionsMode"),
        "attribution": source.get("attribution"),
        "hooks": [entry for entry in hooks if is_guard(entry)],
    }


def put(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def ignored(clone):
    return subprocess.run(["git", "-C", str(clone), "check-ignore", "-q", LOCAL], capture_output=True).returncode == 0


def problems(clone, ours):
    target = clone / LOCAL
    try:
        current = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{clone.name}: {LOCAL} is missing or not valid JSON"]
    found, permissions = [], current.get("permissions", {})
    for key in ("deny", "ask"):
        if permissions.get(key, []) != ours[key]:
            found.append(f"{clone.name}: the {key} list differs from the working folder's")
    if ours["bypass"] and permissions.get("disableBypassPermissionsMode") != ours["bypass"]:
        found.append(f"{clone.name}: the mode without prompts is not switched off")
    if [e for e in current.get("hooks", {}).get("PreToolUse", []) if is_guard(e)] != ours["hooks"]:
        found.append(f"{clone.name}: the guard hook differs from the working folder's")
    if current.get("disableAllHooks"):
        found.append(f"{clone.name}: {LOCAL} switches all hooks off")
    try:
        if json.loads((clone / ".claude" / "settings.json").read_text(encoding="utf-8")).get("disableAllHooks"):
            found.append(f"{clone.name}: the team's own .claude/settings.json switches all hooks off")
    except (OSError, ValueError, AttributeError):
        pass
    if not ignored(clone):
        found.append(f"{clone.name}: {LOCAL} is not ignored by git")
    return found


def write(clone, ours):
    target = clone / LOCAL
    try:
        current = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    except ValueError:
        return print(f"{clone.name}: the existing {LOCAL} is not valid JSON and is left alone")
    permissions = dict(current.get("permissions", {}), deny=ours["deny"], ask=ours["ask"])
    if ours["bypass"]:
        permissions["disableBypassPermissionsMode"] = ours["bypass"]
    hooks = dict(current.get("hooks", {}))
    hooks["PreToolUse"] = ours["hooks"] + [e for e in hooks.get("PreToolUse", []) if not is_guard(e)]
    current.update(permissions=permissions, hooks=hooks)
    if ours["attribution"] is not None:
        current["attribution"] = ours["attribution"]
    target.parent.mkdir(exist_ok=True)
    put(target, json.dumps(current, indent=2, ensure_ascii=False) + "\n")
    if not ignored(clone):
        exclude = clone / ".git" / "info" / "exclude"
        text = exclude.read_text(encoding="utf-8") if exclude.is_file() else ""
        exclude.parent.mkdir(exist_ok=True)
        put(exclude, text + ("\n" if text and not text.endswith("\n") else "") + "/" + LOCAL + "\n")
    print(f"{clone.name}: {LOCAL} written")


def check():
    ours = wanted()
    return [line for clone in clones() for line in problems(clone, ours)]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    if "--check" not in sys.argv[1:]:
        ours = wanted()
        for clone in clones():
            write(clone, ours)
    found = check()
    for line in found:
        print(line)
    print("clone settings: in sync" if not found else f"clone settings: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
