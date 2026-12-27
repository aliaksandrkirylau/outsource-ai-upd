#!/usr/bin/env python3
"""Commit check: a PreToolUse hook for the Bash and PowerShell tools that acts only on `git commit` and `git push`.

Wired in .claude/settings.json through run_commit_check.sh, which starts Python only for a command that names one.
Tests: sh .claude/scripts/py.sh .claude/hooks/test_commit_check.py

deny  an AI mark in the command or the message (a co-author trailer naming an AI, "Generated with ...",
      the robot emoji); a commit with --no-verify, --author or an identity override; a staged secrets
      file, a well-known key pattern in a staged line, a folder of this setup (PRIVATE) staged in
      another repository; a force push; a push with --no-verify; a commit or a push in product/ of
      this working folder that is typed as a command (only lane.py commits there, after the user's
      approval of the task, and it asks this check itself with `lane` set in the event).
      Denied too, because nobody is there to answer a prompt (UNATTENDED):
      an internal ID of the plan in the message of a commit outside the working folder's own repository; a message or a repository the check cannot read.
      The working folder's own repository includes its linked worktrees; a separate clone is another one.
Every other command leaves at once, without output. An internal error blocks a commit or a push (exit 2).

Limits. The line is split with shlex, not by a shell parser. A git call inside `sh -c`, `eval`, an alias,
a script or a Makefile is not seen. A quoted argument made only of `;`, `&` or `|` reads as a separator.
`cd <dir>` in front and `git -C <dir>` are followed, other ways to change the folder are not. One heredoc
form is read: -m "$(cat <<'EOF' ... EOF)". PowerShell is split the same way, with its own escape character and
here-strings (@'...'@); its other syntax is not known here. A second layer under the permission rules, not a sandbox.
"""
import sys

# Bytes read as UTF-8, whatever the system code page: Claude Code sends the event in UTF-8.
RAW = sys.stdin.buffer.read().decode("utf-8", "replace") if __name__ == "__main__" else ""
if __name__ == "__main__" and ("git" not in RAW.lower() or ("commit" not in RAW and "push" not in RAW)):
    sys.exit(0)  # every other command leaves here, before the imports below cost anything

import functools
import json
import os
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Folders of this setup that never enter the product repository: kb/ and outbox/ by name, the other two
# when the staged path also exists here (the product may have a docs/ of its own).
PRIVATE = ("kb", "outbox", "local", "docs")
# Written by lane.py link when this working folder stands inside the project: the project is then the folder around
# it, and nothing under this folder's name may be staged there.
INSIDE = ROOT / "local" / "inside"
# The run goes on without the user, so a doubt is refused with its reason instead of asked. False: ask.
UNATTENDED = True
AI_MARK = re.compile(
    r"co-authored-by:[^\n]*(?:claude|anthropic|openai|chatgpt|\bgpt\b|copilot|gemini|cursor|codex|devin|aider)"
    r"|generated (?:with|by) [^\n]{0,20}(?:claude|anthropic|openai|chatgpt|copilot|codex|\bai\b)|\U0001F916", re.I)
SECRET_FILE = re.compile(
    r"(?:^|/)(?:\.env(?:\.(?!example$|template$|sample$|dist$)[\w.-]+)?|[^/]+\.(?:pem|key|p12|pfx)"
    r"|id_(?:rsa|dsa|ecdsa|ed25519)|\.git-credentials|\.pypirc|\.netrc)$")
KEY = re.compile(
    r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36,}"
    r"|\bgithub_pat_\w{22,}|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}"
    r"|\b[rs]k_live_[A-Za-z0-9]{16,}|\bAIza[\w-]{35}")
HEREDOC = re.compile(r"\A\$\(\s*cat\s+<<-?\s*(['\"]?)(\w+)\1[ \t]*\n(.*?)\n[ \t]*\2\s*\)\Z", re.S)
HERE_STRING = re.compile(r"@(['\"])[ \t]*\r?\n(.*?)\r?\n\1@", re.S)  # PowerShell
COMPUTED = re.compile(r"\$\(|`|\$\{?[A-Za-z_]|\$\Z|\A\s*\Z")  # `$` at the end or nothing: -m $(...) without quotes
GIT = re.compile(r"(?:.*[/\\])?git(?:\.exe)?", re.I | re.S)
IDENTITY = r"GIT_(?:AUTHOR|COMMITTER)_(?:NAME|EMAIL)"
FALLBACK_IDS = "T-NN D-NNN Q-NN FR-NN NFR-NN BL-NN S-NN A-NN X-NN B-NN R-NN TD-NN E-NN"
SEPARATORS = "();<>|&\n"


def split(command, powershell=False):
    """Return the words and the separators of a command line, continued lines joined."""
    blocks = []
    if powershell:  # a here-string is one word, whatever quotes it holds
        command = HERE_STRING.sub(lambda m: blocks.append(m.group(2)) or "\0%d\0" % (len(blocks) - 1), command)
        command = re.sub(r"`\r?\n", " ", command)
    else:
        command = re.sub(r"(?<!\\)\\\r?\n", "", command)
    lexer = shlex.shlex(command, posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    if powershell:
        lexer.escape = "`"
    return [re.sub("\0(\\d+)\0", lambda m: blocks[int(m.group(1))], word) for word in lexer]


def separator(token):
    return bool(token) and all(c in SEPARATORS for c in token)


def place(folder, name):
    """The path `name` seen from `folder`; Git Bash on Windows writes D:/x as /d/x."""
    drive = re.match(r"/([A-Za-z])(?:/|\Z)", name) if os.name == "nt" else None
    return folder / (drive.group(1) + ":/" + name[drive.end():] if drive else name)


def git_calls(tokens, cwd, powershell=False):
    """Yield (subcommand, arguments, folder, identity override) for every git commit and git push."""
    start = 0
    set_before = powershell and any(re.match(r"\$env:" + IDENTITY, t, re.I) for t in tokens)
    for i, token in enumerate(tokens):
        if separator(token):
            start = i + 1
        elif i == start and i + 1 < len(tokens) and (
                token == "cd" or powershell and token.lower() in ("cd", "chdir", "sl", "set-location")):
            named = powershell and tokens[i + 1].startswith("-") and i + 2 < len(tokens)  # Set-Location -Path <dir>
            cwd = place(cwd, tokens[i + 2 if named else i + 1])
        elif GIT.fullmatch(token):
            override = set_before or any(re.match(IDENTITY + "=", t) for t in tokens[start:i])
            folder, j = cwd, i + 1
            while j < len(tokens) and tokens[j].startswith("-"):
                if tokens[j] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") and j + 1 < len(tokens):
                    j += 1
                    folder = place(folder, tokens[j]) if tokens[j - 1] == "-C" else folder
                    override = override or bool(re.match(r"user\.(name|email)=", tokens[j], re.I))
                j += 1
            if j < len(tokens) and tokens[j] in ("commit", "push"):
                end = j + 1
                while end < len(tokens) and not separator(tokens[end]):
                    end += 1
                yield tokens[j], tokens[j + 1:end], folder, override


def commit_arguments(args):
    """Return (flags, messages, message files, has path arguments)."""
    flags, messages, files, paths, i = set(), [], [], False, 0
    while i < len(args):
        arg, i = args[i], i + 1
        name, equals, value = arg.partition("=")
        if name in ("--message", "--file"):
            if not equals:
                value, i = "".join(args[i:i + 1]), i + 1
            (messages if name == "--message" else files).append(value)
        elif arg.startswith("--"):
            flags.add(name)
        elif arg.startswith("-") and len(arg) > 1:
            for at, letter in enumerate(arg[1:], 2):
                if letter in "Su":  # the rest of the word is the value of -S or -u
                    break
                if letter in "mFCct":  # these take a value: the rest of the word, or the next word
                    value = arg[at:]
                    if not value:
                        value, i = "".join(args[i:i + 1]), i + 1
                    {"m": messages, "F": files}.get(letter, []).append(value)
                    break
                flags.add("-" + letter)
        elif not arg.isdigit():  # a bare number belongs to a redirection such as 2>&1
            paths = True
    return flags, messages, files, paths


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), "-c", "core.quotePath=false", *args], capture_output=True,
                          encoding="utf-8", errors="replace", timeout=10)
    if done.returncode != 0:
        raise OSError(done.stderr.strip()[:200] or "git failed")
    return done.stdout


@functools.lru_cache(maxsize=None)
def own_repository(top):  # the working folder itself, or a linked worktree of its repository (same git store)
    if top == ROOT:
        return True
    try:
        mine, theirs = (Path(folder, git(folder, "rev-parse", "--git-common-dir").strip()).resolve() for folder in (ROOT, top))
    except OSError:
        return False  # the working folder is not a repository: every other repository is another one
    return mine == theirs


def check_commit(args, folder, override, command, deny, ask):
    flags, messages, files, paths = commit_arguments(args)
    if flags & {"--no-verify", "-n"}:
        deny.append("the commit skips the hooks of the repository (--no-verify)")
    if override or "--author" in flags:
        deny.append("the commit changes the author or the git identity")
    text, unread = [], not (messages or files)
    for message in messages:
        heredoc = HEREDOC.match(message)
        text.append(heredoc.group(3) if heredoc else message)
        unread = unread or bool(COMPUTED.search(text[-1]) and not (heredoc and heredoc.group(1)))
    for name in files:
        try:
            text.append(place(folder, name).read_text(encoding="utf-8", errors="replace"))
        except OSError:
            unread = True
    text = "\n\n".join(text)
    if AI_MARK.search(command) or AI_MARK.search(text):
        deny.append("the commit message carries an AI mark (a co-author trailer, a 'Generated with' line or the robot emoji): remove it")
    if unread:
        ask.append("the check cannot read the whole commit message (computed at run time, stdin, editor or a reused message)")
    try:
        top = Path(git(folder, "rev-parse", "--show-toplevel").strip()).resolve()
    except OSError:
        ask.append("the check cannot find the repository of this commit, so the staged files are not checked")
        return
    rules = ROOT / "kb" / "README.md"
    names = (rules.read_text(encoding="utf-8", errors="replace") if rules.is_file() else "") + " " + FALLBACK_IDS
    forms = sorted({r"%s-\d{%d,}" % (prefix, len(n)) for prefix, n in re.findall(r"\b([A-Z]{1,3})-(N{2,})\b", names)})
    ids = sorted(set(re.findall(r"(?<![\w-])(?:%s)(?!\w)" % "|".join(forms), text)))
    if ids and not own_repository(top):  # the working folder's own history may name its IDs
        ask.append("the commit message holds what looks like an internal ID (%s): write the message in plain words, "
                   "without it" % ", ".join(ids))
    whole = paths or flags & {"-a", "--all", "-i", "--include", "-o", "--only"}
    for extra in (["--cached"], []) if whole else (["--cached"],):
        for path in filter(None, git(top, "diff", "--name-only", "-z", "--diff-filter=ACMR", *extra).split("\0")):
            first = path.split("/", 1)[0]
            if SECRET_FILE.search(path):
                deny.append("a secrets file is staged: " + path)
            if first in PRIVATE and (first in ("kb", "outbox") or (ROOT / path).exists()) and not own_repository(top):
                deny.append("a file of the working folder is staged in another repository: " + path)
            if first == ROOT.name and INSIDE.is_file() and top == ROOT.parent:
                deny.append("a file of the working folder is staged in the project around it: " + path)
        path = "?"
        for line in git(top, "diff", "-U0", "--no-color", "--no-ext-diff", *extra).splitlines():
            if line.startswith("+++ "):
                path = line[6:]
            elif line.startswith("+") and KEY.search(line):
                deny.append("a staged line looks like a key or a token, in " + path)


def check_push(args, deny):
    for arg in args:
        short = arg[1:].split("o", 1)[0] if re.fullmatch(r"-[A-Za-z0-9]+", arg) else ""  # -o takes a value
        if arg.startswith("--force") or arg == "--mirror" or "f" in short or arg.startswith("+"):
            deny.append("a force push (%s)" % arg)
        if arg == "--no-verify":
            deny.append("the push skips the hooks of the repository (--no-verify)")


def in_product(folder):
    """True for the connected project and every folder inside it: product/ of this working folder (a clone, or a
    link to the user's own folder), or the folder around this one when the working folder stands inside the project."""
    product = ROOT.parent if INSIDE.is_file() else (ROOT / "product").resolve()
    try:
        folder = Path(folder).resolve()
    except OSError:
        return False
    return folder == product or product in folder.parents


def check(event):
    """Return None (no opinion) or (decision, reason)."""
    command, powershell = event.get("tool_input", {}).get("command", ""), event.get("tool_name") == "PowerShell"
    deny, ask = [], []
    try:
        calls = list(git_calls(split(command, powershell), place(Path.cwd(), event.get("cwd") or "."), powershell))
    except ValueError:  # shlex could not split the line
        if not re.search(r"\bgit\b[^\n;|&]*\b(?:commit|push)\b", command, re.I):
            return None
        calls = []
        ask.append("the check cannot split this command line, so the commit or push in it is not checked")
        if AI_MARK.search(command):
            deny.append("the command carries an AI mark (a co-author trailer, a 'Generated with' line or the robot emoji)")
    for subcommand, args, folder, override in calls:
        if not event.get("lane") and in_product(folder):
            deny.append("a commit or a push in product/ is made only by lane.py, after the user approved the task "
                        "(lane.py approve, then lane.py land): never typed as a command")
        if subcommand == "commit":
            check_commit(args, folder, override, command, deny, ask)
        else:
            check_push(args, deny)
    if ask and not deny and (UNATTENDED or event.get("permission_mode") in ("bypassPermissions", "dontAsk")):
        deny = ask + ["no prompt is possible here: change the command, for example git commit -m '<message>'"]
    if not deny and not ask:
        return None
    return ("deny" if deny else "ask"), "Commit check: " + "; ".join(list(dict.fromkeys(deny or ask))[:8]) + "."


def main():
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        event = json.loads(RAW)
        result = check(event) if event.get("tool_name") in ("Bash", "PowerShell") else None
    except Exception as error:  # fail closed: only a command that names a commit or a push gets here
        print("Commit check failed (%s: %s). The command is blocked. Repair .claude/hooks/commit_check.py, test: "
              "sh .claude/scripts/py.sh .claude/hooks/test_commit_check.py" % (type(error).__name__, error), file=sys.stderr)
        return 2
    if result:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": result[0],
                                                 "permissionDecisionReason": result[1]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
