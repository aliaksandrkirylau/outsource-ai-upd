#!/usr/bin/env python3
"""Mechanical checks of the Claude Code setup of this working folder.

Run from anywhere: python3 -I .claude/scripts/setup_check.py
Prints one line per finding and a summary. Exit code 1 when there is an ERROR.
Used by /checkup Step 3 (report only) and by /claude-setup Step 6 (verify).

Checks:
  - a path in backticks that points into this folder exists;
  - every skill folder has a SKILL.md whose `name` equals the folder name and a description;
  - every user-invocable skill is named in CLAUDE.md, section Workflow;
  - every `skills:` entry of an agent has a skill folder; the frontmatter of agents and skills holds
    only known fields, known tool names, a known model and effort;
  - kb/repos/team-skills.md has a row for every skill folder of the clones, agrees with the guard's
    floor (SKILL_NEVER), and no repository note holds a verdict column of its own;
  - the agents the guard holds to a role are exactly the agent files; the header fields the task skill
    assigns to a writer are exactly the fields of the card template;
  - .claude/settings.json parses, every permission rule has the form of one, the guard hook is
    registered there with `onFailure: block` and its script exists;
  - the same guard hook entries stand in ~/.claude/settings.json (a session started inside a clone
    reads only that file and the clone's own settings);
  - every team clone has the local settings file written by sync_clone_settings.py, in sync and
    ignored by git, and no settings file switches the hooks off;
  - no em dash or en dash and no template placeholder in the setup files;
  - words of the template that this project replaced do not come back (STALE below).
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / ".claude"

# Paths that are named on purpose and appear only later or never.
ABSENT_BY_DESIGN = (
    "kb/archive", "kb/prep/daily.md", "kb/prep/review.md", "kb/prep/demo.md", ".claude/settings.local.json",
    "local/", "outbox/", "docs/", "product/", "kb/tasks/PROJ-", "kb/worklog/", "kb/meetings/", "kb/sources/S-",
)
# Words the adaptation replaced: (pattern, what to write instead). Checked in the setup files only.
STALE: list[tuple[str, str]] = [
    (r"\bT-NNN\b", "a task ID is a Jira key (PROJ-NNN)"),
    (r"product/CLAUDE\.md", "the team's own CLAUDE.md or AGENTS.md of a repository, and kb/repos/<name>.md"),
    (r"(?i)\bthe customer\b|\bcustomer's\b", "there is no customer here: the team, a teammate, a caller"),
    (r"prep/demo\.md", "the sprint review briefing is kb/prep/review.md"),
]

errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def setup_files() -> list[Path]:
    files = [ROOT / "CLAUDE.md", ROOT / "kb" / "README.md", ROOT / "kb" / "tasks" / "_template.md", ROOT / "kb" / "templates.md", ROOT / "guide" / "cheat-sheet.md"]
    files += sorted(CLAUDE.glob("agents/*.md")) + sorted(CLAUDE.glob("skills/*/SKILL.md")) + sorted(CLAUDE.glob("rules/*.md"))
    return [f for f in files if f.exists()]


def frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text().split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    fields: dict[str, str] = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        match = re.match(r"^([A-Za-z-]+):\s*(.*)$", line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip()
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return {}


def check_paths(files: list[Path]) -> None:
    pattern = re.compile(r"`((?:kb|\.claude|guide|local|outbox|docs|product)/[^`\s]*)`")
    for path in files:
        for number, line in enumerate(path.read_text().split("\n"), 1):
            for found in pattern.findall(line):
                target = found.rstrip(".,;:")
                if re.search(r"[<>*{}$]|NNN|YYYY|\.\.\.", target):
                    continue
                if any(target.startswith(prefix) for prefix in ABSENT_BY_DESIGN):
                    continue
                if not (ROOT / target).exists():
                    errors.append(f"{rel(path)}:{number} names `{target}`, which does not exist")


def check_skills() -> None:
    workflow = ""
    claude_md = (ROOT / "CLAUDE.md").read_text()
    match = re.search(r"## Workflow\n(.*?)\n## ", claude_md, re.S)
    if match:
        workflow = match.group(1)
    names: set[str] = set()
    for folder in sorted(p for p in (CLAUDE / "skills").iterdir() if p.is_dir()):
        skill = folder / "SKILL.md"
        if not skill.exists():
            errors.append(f"{rel(folder)} has no SKILL.md")
            continue
        fields = frontmatter(skill)
        names.add(folder.name)
        if fields.get("name") != folder.name:
            errors.append(f"{rel(skill)}:1 frontmatter `name` is '{fields.get('name')}', the folder is '{folder.name}'")
        if not fields.get("description"):
            errors.append(f"{rel(skill)}:1 frontmatter has no `description`")
        if fields.get("user-invocable", "true") != "false" and not re.search(rf"`/?{re.escape(folder.name)}\b", workflow):
            errors.append(f"{rel(skill)}:1 the skill is user-invocable and not named in CLAUDE.md, section Workflow")
    for agent in sorted(CLAUDE.glob("agents/*.md")):
        text = agent.read_text().split("\n---", 1)[0]
        fields = frontmatter(agent)
        if fields.get("name") != agent.stem:
            errors.append(f"{rel(agent)}:1 frontmatter `name` is '{fields.get('name')}', the file is '{agent.stem}'")
        block = re.search(r"^skills:\n((?:\s+-\s+\S+\n?)+)", text, re.M)
        for entry in re.findall(r"-\s+(\S+)", block.group(1)) if block else []:
            if entry not in names:
                errors.append(f"{rel(agent)}:1 lists the skill '{entry}', which has no folder")


AGENT_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "effort", "color", "skills", "permissionMode",
    "mcpServers", "hooks", "maxTurns", "memory", "background", "isolation",
}
SKILL_FIELDS = {
    "name", "description", "argument-hint", "disable-model-invocation", "user-invocable", "allowed-tools", "model",
    "effort", "context", "agent", "hooks", "paths", "when_to_use", "shell",
}
TOOLS = {
    "Read", "Grep", "Glob", "Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "WebFetch", "WebSearch", "Skill",
    "Agent", "Task", "TodoWrite", "ToolSearch",
}
MODELS = {"opus", "sonnet", "haiku", "fable", "inherit"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


def check_frontmatter() -> None:
    for agent in sorted(CLAUDE.glob("agents/*.md")):
        fields = frontmatter(agent)
        for key in sorted(set(fields) - AGENT_FIELDS):
            warnings.append(f"{rel(agent)}:1 frontmatter field '{key}' is not a known agent field")
        if not fields.get("description"):
            errors.append(f"{rel(agent)}:1 frontmatter has no `description`")
        for tool in [t.strip() for t in fields.get("tools", "").split(",") if t.strip()]:
            if tool not in TOOLS and not tool.startswith("mcp__"):
                errors.append(f"{rel(agent)}:1 lists the tool '{tool}', which is not a tool name")
        model = fields.get("model", "inherit")
        if model not in MODELS and not model.startswith("claude-"):
            errors.append(f"{rel(agent)}:1 model '{model}' is not a model name")
        if fields.get("effort", "medium") not in EFFORTS:
            errors.append(f"{rel(agent)}:1 effort '{fields.get('effort')}' is not an effort level")
    for skill in sorted(CLAUDE.glob("skills/*/SKILL.md")):
        fields = frontmatter(skill)
        for key in sorted(set(fields) - SKILL_FIELDS):
            warnings.append(f"{rel(skill)}:1 frontmatter field '{key}' is not a known skill field")
        for key in ("disable-model-invocation", "user-invocable"):
            if fields.get(key, "true") not in ("true", "false"):
                errors.append(f"{rel(skill)}:1 frontmatter `{key}` is '{fields[key]}', expected true or false")


def check_roles() -> None:
    """What the guard, the task skill and the card template say about roles and fields is one statement."""
    guard = (CLAUDE / "hooks" / "guard.py").read_text()
    named = re.search(r"^PIPELINE_AGENTS = \{([^}]*)\}", guard, re.M)
    monitor = re.search(r'^INBOX_MONITOR = "([^"]+)"', guard, re.M)
    # The inbox monitor is no pipeline agent: the guard holds it to its role by INBOX_MONITOR.
    agents = {path.stem for path in CLAUDE.glob("agents/*.md")} - ({monitor.group(1)} if monitor else set())
    if not monitor and (CLAUDE / "agents" / "inbox-monitor.md").exists():
        errors.append(".claude/hooks/guard.py:1 INBOX_MONITOR not found: the guard does not hold the inbox monitor to its role")
    if not named:
        errors.append(".claude/hooks/guard.py:1 PIPELINE_AGENTS not found: the guard does not hold the agents to their roles")
    elif set(re.findall(r'"([^"]+)"', named.group(1))) != agents:
        errors.append(
            f".claude/hooks/guard.py:1 PIPELINE_AGENTS is {sorted(re.findall(chr(34) + '([^' + chr(34) + ']+)' + chr(34), named.group(1)))}, "
            f"the agent files are {sorted(agents)}"
        )
    skill, template = CLAUDE / "skills" / "task" / "SKILL.md", ROOT / "kb" / "tasks" / "_template.md"
    if not skill.exists() or not template.exists():
        return
    section = re.search(r"## Card header[^\n]*\n(.*?)\n## ", skill.read_text(), re.S)
    assigned: list[str] = []
    for line in (section.group(1).split("\n") if section else []):
        if line.startswith("|") and "Writer" not in line and "---" not in line:
            assigned += re.findall(r"`([A-Z][A-Za-z ]*):`", line)
    in_template = []
    for line in template.read_text().split("\n"):
        if line.startswith("## "):
            break
        match = re.match(r"^- ([A-Z][A-Za-z ]*):", line)
        if match:
            in_template.append(match.group(1))
    for label in sorted(set(assigned) - set(in_template)):
        errors.append(f"{rel(skill)}:1 assigns the header field '{label}:', which the card template lacks")
    for label in sorted(set(in_template) - set(assigned)):
        errors.append(f"{rel(template)}:1 has the header field '{label}:', which the task skill assigns to no writer")
    for label in sorted({label for label in assigned if assigned.count(label) > 1}):
        errors.append(f"{rel(skill)}:1 assigns the header field '{label}:' to two writers")


def check_team_skills() -> None:
    """The one table of team skills against the clones and against the guard's floor."""
    table = ROOT / "kb" / "repos" / "team-skills.md"
    if not table.exists():
        errors.append("kb/repos/team-skills.md is missing: every team skill asks, and the notes point at nothing")
        return
    rows: dict[str, str] = {}
    for line in table.read_text().split("\n"):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"`[\w.-]+`", cells[0]):
            if cells[2] not in ("use", "ask", "never"):
                errors.append(f"{rel(table)}:1 the row {cells[0]} has the verdict '{cells[2]}', allowed: use, ask, never")
            rows[cells[0].strip("`")] = cells[2]
    found: set[str] = set()
    for clone in sorted((ROOT / "product").glob("acme-*")):
        for sub in (".claude/skills", ".agents/skills"):
            if (clone / sub).is_dir():
                found |= {path.name for path in (clone / sub).iterdir() if path.is_dir() and not path.name.startswith("_")}
    for name in sorted(found - set(rows)):
        warnings.append(f"{rel(table)}:1 the team skill '{name}' has no row: it asks until it gets one")
    for name in sorted(set(rows) - found):
        warnings.append(f"{rel(table)}:1 the row '{name}' names a skill no clone holds")
    guard = (CLAUDE / "hooks" / "guard.py").read_text()
    floor = re.search(r"^SKILL_NEVER = \{(.*?)^\}", guard, re.M | re.S)
    if not floor:
        errors.append(".claude/hooks/guard.py:1 SKILL_NEVER not found: the guard has no floor for team skills")
        return
    for name in re.findall(r'^\s+"([\w.-]+)":', floor.group(1), re.M):
        if rows.get(name, "never") != "never":
            errors.append(f"{rel(table)}:1 '{name}' is '{rows[name]}' in the table, the guard refuses it whatever the table says")
    for note in sorted((ROOT / "kb" / "repos").glob("*.md")):
        if note.name in ("team-skills.md", "_template.md", "README.md"):
            continue
        for number, line in enumerate(note.read_text().split("\n"), 1):
            if line.startswith("|") and re.search(r"\|\s*Verdict\s*\|\s*$", line):
                errors.append(f"{rel(note)}:{number} holds a verdict column of its own: the verdict on a team skill stands only in kb/repos/team-skills.md")


RULE = re.compile(r"^(?:(?:Bash|Read|Edit|Write|WebFetch|WebSearch|Skill|Agent|Grep|Glob|NotebookEdit)\(.+\)|mcp__[\w.-]+)$")


def guard_entries(data: dict) -> list[dict]:
    return [
        entry for entry in data.get("hooks", {}).get("PreToolUse", [])
        if any("hooks/guard.py" in str(hook.get("command", "")) for hook in entry.get("hooks", []))
    ]


def check_settings() -> None:
    settings = CLAUDE / "settings.json"
    try:
        data = json.loads(settings.read_text())
    except (OSError, ValueError) as error:
        errors.append(f"{rel(settings)}:1 does not parse: {error}")
        return
    for key in ("deny", "ask", "allow"):
        for rule in data.get("permissions", {}).get(key, []):
            if not RULE.match(rule):
                errors.append(f"{rel(settings)}:1 '{rule}' in permissions.{key} does not have the form of a permission rule")
    for group in data.get("hooks", {}).values():
        for entry in group:
            for hook in entry.get("hooks", []):
                for word in re.findall(r"[\w./~-]+\.py", str(hook.get("command", ""))):
                    if not Path(word).expanduser().exists():
                        errors.append(f"{rel(settings)}:1 a hook calls {word}, which does not exist")
    entries = guard_entries(data)
    if not entries:
        errors.append(f"{rel(settings)}:1 no PreToolUse entry calls hooks/guard.py")
    for entry in entries:
        for hook in entry.get("hooks", []):
            if hook.get("onFailure") != "block":
                errors.append(f"{rel(settings)}:1 a guard hook entry does not set onFailure to block: a guard that fails or times out would let the call through")
    if data.get("disableAllHooks"):
        errors.append(f"{rel(settings)}:1 disableAllHooks is set: the guard does not run")
    # The user file: a session started inside a clone reads it, not this folder's settings.
    user = Path.home() / ".claude" / "settings.json"
    try:
        user_data = json.loads(user.read_text())
    except (OSError, ValueError):
        errors.append("~/.claude/settings.json is missing or does not parse: a session started outside this folder runs without the guard")
    else:
        if guard_entries(user_data) != entries:
            errors.append("~/.claude/settings.json: its guard hook entries differ from this folder's")
        if user_data.get("disableAllHooks"):
            errors.append("~/.claude/settings.json: disableAllHooks is set, the guard does not run")
    # The clones: the same lists in their untracked local settings.
    spec = importlib.util.spec_from_file_location("sync_clone_settings", CLAUDE / "scripts" / "sync_clone_settings.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    for line in sync.check():
        errors.append(f"clone settings: {line} (run .claude/scripts/sync_clone_settings.py)")
    attribution = data.get("attribution", {})
    if "Co-Authored-By" not in str(attribution.get("commit", "")):
        warnings.append(f"{rel(settings)}:1 attribution.commit is not the team's trailer (CLAUDE.md, section Git)")


def check_text(files: list[Path]) -> None:
    for path in files:
        for number, line in enumerate(path.read_text().split("\n"), 1):
            if ("–" in line or "—" in line) and "No em dash" not in line:
                errors.append(f"{rel(path)}:{number} em or en dash")
            if "{{" in line:
                errors.append(f"{rel(path)}:{number} template placeholder")
            for pattern, instead in STALE:
                if re.search(pattern, line):
                    errors.append(f"{rel(path)}:{number} template wording '{re.search(pattern, line).group(0)}': {instead}")


def main() -> int:
    files = setup_files()
    check_paths(files)
    check_skills()
    check_frontmatter()
    check_roles()
    check_team_skills()
    check_settings()
    check_text(files)
    for line in errors:
        print("ERROR", line)
    for line in warnings:
        print("WARN ", line)
    if errors or warnings:
        print(f"setup check: {len(errors)} errors, {len(warnings)} warnings")
    else:
        print("setup check: clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
