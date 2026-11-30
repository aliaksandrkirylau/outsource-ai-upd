#!/usr/bin/env python3
"""Give every team clone the limits of this working folder.

Claude Code reads project settings only from the folder a session starts in. A session started
inside `product/<repo>/` therefore does not load `.claude/settings.json` of this folder. This script
writes the same deny list, ask list and guard hook into `product/<repo>/.claude/settings.local.json`:
the personal settings file of a project, which git does not track. Where a clone's own `.gitignore`
does not cover that file, its path is added to the clone's `.git/info/exclude` (local, untracked).

An existing file is merged, not replaced: allow rules and other keys in it stay.

Run from anywhere:
  python3 -I .claude/scripts/sync_clone_settings.py           write the file of every clone
  python3 -I .claude/scripts/sync_clone_settings.py --check   change nothing, report what is out of sync
Exit code 1 when --check finds a difference.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".claude" / "settings.json"
LOCAL = ".claude/settings.local.json"


def clones() -> list[Path]:
    product = ROOT / "product"
    if not product.is_dir():  # a fresh folder: no clone yet, nothing to sync
        return []
    return sorted(p for p in product.iterdir() if (p / ".git").is_dir())


def for_clone(rule: str) -> list[str]:
    """Translate a rule of the working folder into the rules a session rooted in a clone needs."""
    match = re.fullmatch(r"Edit\(/product/\*\*/(.+)\)", rule)
    if match:  # a team agent or CI file: at the root of the clone, and below it
        return [f"Edit(/{match.group(1)})", f"Edit(/**/{match.group(1)})"]
    if rule in (
        "Edit(/docs/**)", "Edit(/.claude/settings.json)", "Edit(/.claude/settings.local.json)", "Edit(/.claude/hooks/**)",
        "Edit(/.claude/launch.json)", "Edit(/.mcp.json)",
    ):
        return []  # they name files of the working folder itself
    if re.fullmatch(r"Bash\((?:rm|mv|cp) (?:\* )?docs/\*\)", rule):
        return []
    return [rule]


def wanted() -> dict:
    source = json.loads(SOURCE.read_text())
    permissions = source.get("permissions", {})
    result = {
        "permissions": {
            "deny": [new for rule in permissions.get("deny", []) for new in for_clone(rule)],
            "ask": [new for rule in permissions.get("ask", []) for new in for_clone(rule)],
        },
        "hooks": {"PreToolUse": source.get("hooks", {}).get("PreToolUse", [])},
    }
    if "allow" in permissions:
        result["permissions"]["allow"] = list(permissions["allow"])
    if "disableBypassPermissionsMode" in permissions:
        result["permissions"]["disableBypassPermissionsMode"] = permissions["disableBypassPermissionsMode"]
    if "attribution" in source:
        result["attribution"] = source["attribution"]
    return result


def is_guard_entry(entry: dict) -> bool:
    return any("hooks/guard.py" in str(hook.get("command", "")) for hook in entry.get("hooks", []))


def merged(existing: dict, ours: dict) -> dict:
    result = dict(existing)
    permissions = dict(existing.get("permissions", {}))
    for key in ("deny", "ask", "allow"):
        mine = ours["permissions"].get(key, [])
        # deny and ask are this folder's lists and nothing else, so that a rule dropped here is dropped
        # there too; allow also keeps what Claude Code stored when the developer chose "always allow"
        kept = [rule for rule in permissions.get(key, []) if rule not in mine] if key == "allow" else []
        if mine or kept:
            permissions[key] = mine + kept
        else:
            permissions.pop(key, None)
    if "disableBypassPermissionsMode" in ours["permissions"]:
        permissions["disableBypassPermissionsMode"] = ours["permissions"]["disableBypassPermissionsMode"]
    result["permissions"] = permissions
    hooks = dict(existing.get("hooks", {}))
    others = [entry for entry in hooks.get("PreToolUse", []) if not is_guard_entry(entry)]
    hooks["PreToolUse"] = ours["hooks"]["PreToolUse"] + others
    result["hooks"] = hooks
    if "attribution" in ours:
        result["attribution"] = ours["attribution"]
    return result


def ignored(clone: Path) -> bool:
    run = subprocess.run(["git", "-C", str(clone), "check-ignore", "-q", LOCAL], capture_output=True, check=False)
    return run.returncode == 0


def problems(clone: Path, ours: dict) -> list[str]:
    """What is missing in one clone. Empty when it is in sync."""
    found: list[str] = []
    target = clone / LOCAL
    if not target.is_file():
        return [f"{clone.name}: {LOCAL} is missing"]
    try:
        current = json.loads(target.read_text())
    except ValueError:
        return [f"{clone.name}: {LOCAL} is not valid JSON"]
    for key in ("deny", "ask", "allow"):
        have = current.get("permissions", {}).get(key, [])
        missing = [rule for rule in ours["permissions"].get(key, []) if rule not in have]
        if missing:
            found.append(f"{clone.name}: {len(missing)} {key} rules are missing, for example {missing[0]}")
        extra = [rule for rule in have if rule not in ours["permissions"].get(key, [])] if key != "allow" else []
        if extra:
            found.append(f"{clone.name}: {len(extra)} {key} rules are not in the working folder's list, for example {extra[0]}")
    wanted_switch = ours["permissions"].get("disableBypassPermissionsMode")
    if wanted_switch and current.get("permissions", {}).get("disableBypassPermissionsMode") != wanted_switch:
        found.append(f"{clone.name}: the mode without prompts is not switched off there")
    guard_entries = [entry for entry in current.get("hooks", {}).get("PreToolUse", []) if is_guard_entry(entry)]
    if guard_entries != ours["hooks"]["PreToolUse"]:
        found.append(f"{clone.name}: the guard hook entries differ from the working folder's")
    if current.get("disableAllHooks"):
        found.append(f"{clone.name}: {LOCAL} switches all hooks off")
    if not ignored(clone):
        found.append(f"{clone.name}: {LOCAL} is not ignored by git")
    return found


def team_switches_hooks_off(clone: Path) -> bool:
    shared = clone / ".claude" / "settings.json"
    try:
        return bool(json.loads(shared.read_text()).get("disableAllHooks")) if shared.is_file() else False
    except ValueError:
        return False


def check() -> list[str]:
    ours = wanted()
    found: list[str] = []
    for clone in clones():
        found += problems(clone, ours)
        if team_switches_hooks_off(clone):
            found.append(f"{clone.name}: the team's own .claude/settings.json sets disableAllHooks, so no hook runs in a session started there")
    return found


def write() -> None:
    ours = wanted()
    for clone in clones():
        target = clone / LOCAL
        existing: dict = {}
        if target.is_file():
            try:
                existing = json.loads(target.read_text())
            except ValueError:
                print(f"{clone.name}: the existing {LOCAL} is not valid JSON and is left alone")
                continue
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(merged(existing, ours), indent=2, ensure_ascii=False) + "\n")
        note = ""
        if not ignored(clone):
            exclude = clone / ".git" / "info" / "exclude"
            line = "/" + LOCAL
            text = exclude.read_text() if exclude.is_file() else ""
            if line not in text.split("\n"):
                exclude.parent.mkdir(exist_ok=True)
                exclude.write_text(text + ("" if text.endswith("\n") or not text else "\n") + line + "\n")
            note = " (path added to .git/info/exclude)"
        print(f"{clone.name}: {LOCAL} written{note}")


def main() -> int:
    if "--check" in sys.argv[1:]:
        found = check()
        for line in found:
            print(line)
        print("clone settings: in sync" if not found else f"clone settings: {len(found)} problem(s)")
        return 1 if found else 0
    write()
    found = check()
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
