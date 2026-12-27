#!/usr/bin/env python3
"""The cheap facts about an existing project, collected in seconds before anybody reads its code.

  sh .claude/scripts/py.sh .claude/scripts/facts.py [--dir product]

Prints Markdown: the repository (branch, remote, branches, last commits, how the commit messages look), the size by
language and folder, the manifests and what they name, entry points and commands, tests and lint, CI and deploy
files, migrations, the names of the settings, where the risky words stand, the project's own documents, nested parts.

It only reads. It reads tracked files, so an untracked .env is never opened; a file whose name says secrets is
never opened either, tracked or not, and only its name is printed. Values of settings are never printed, a
password in a remote link or in a command line is replaced by ***. Nothing is installed, started or changed.
The output is a start for the reader, not a verdict: every line still has to be confirmed in the code.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES, MAX_FILES = 1_000_000, 6000
SECRET = re.compile(
    r"(?:^|/)(?:\.env(?:\.(?!example$|template$|sample$|dist$)[\w.-]+)?|[^/]+\.(?:pem|key|p12|pfx)|id_(?:rsa|dsa|ecdsa|ed25519)"
    r"|\.git-credentials|\.pypirc|\.netrc|credentials[\w.-]*\.json|token[\w.-]*\.json|service[_-]?account[\w.-]*\.json)$", re.I)
EXAMPLE = re.compile(r"(?:^|/)(?:\.env\.(?:example|sample|template|dist)|env\.example|example\.env)$", re.I)
SKIP = re.compile(
    r"(?:^|/)(?:node_modules|vendor|dist|build|\.venv|venv|__pycache__|staticfiles)/|\.min\.(?:js|css)$"
    r"|(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock|Pipfile\.lock|composer\.lock|Cargo\.lock|go\.sum)$")
LANGUAGES = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".vue": "Vue", ".svelte": "Svelte", ".go": "Go", ".rs": "Rust", ".php": "PHP", ".rb": "Ruby", ".java": "Java", ".kt": "Kotlin",
    ".cs": "C#", ".swift": "Swift", ".sql": "SQL", ".sh": "Shell", ".html": "HTML", ".css": "CSS", ".scss": "CSS"}
CONFIG = {".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".txt", ".service"}
MANIFEST = re.compile(r"(?:^|/)(?:requirements[\w.-]*\.txt|requirements/[\w.-]+\.txt|pyproject\.toml|Pipfile|setup\.py|package\.json"
                      r"|go\.mod|Cargo\.toml|composer\.json|Gemfile|pom\.xml|build\.gradle(?:\.kts)?)$")
KNOWN = {
    "django": "Django", "djangorestframework": "Django REST framework", "flask": "Flask", "fastapi": "FastAPI",
    "aiohttp": "aiohttp", "aiogram": "aiogram (Telegram bot)", "pytelegrambotapi": "pyTelegramBotAPI (Telegram bot)",
    "python-telegram-bot": "python-telegram-bot (Telegram bot)", "telethon": "Telethon (Telegram client)",
    "pyrogram": "Pyrogram (Telegram client)", "discord.py": "discord.py (bot)", "celery": "Celery (background tasks)",
    "apscheduler": "APScheduler (scheduled jobs)", "rq": "RQ (background tasks)", "sqlalchemy": "SQLAlchemy",
    "alembic": "Alembic (migrations)", "psycopg2": "PostgreSQL", "psycopg2-binary": "PostgreSQL", "psycopg": "PostgreSQL",
    "asyncpg": "PostgreSQL", "mysqlclient": "MySQL", "pymysql": "MySQL", "pymongo": "MongoDB", "motor": "MongoDB",
    "redis": "Redis", "pytest": "pytest", "gunicorn": "gunicorn", "uvicorn": "uvicorn", "stripe": "Stripe (payments)",
    "yookassa": "YooKassa (payments)", "gspread": "Google Sheets", "google-api-python-client": "Google API", "boto3": "AWS",
    "openai": "OpenAI API", "anthropic": "Anthropic API", "sentry-sdk": "Sentry", "express": "Express", "next": "Next.js",
    "react": "React", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte", "@nestjs/core": "NestJS", "prisma": "Prisma",
    "sequelize": "Sequelize", "typeorm": "TypeORM", "mongoose": "MongoDB", "pg": "PostgreSQL", "telegraf": "Telegraf (Telegram bot)",
    "grammy": "grammY (Telegram bot)", "node-telegram-bot-api": "node-telegram-bot-api (Telegram bot)", "jest": "Jest",
    "vitest": "Vitest", "eslint": "ESLint", "prettier": "Prettier", "ruff": "Ruff", "black": "Black", "flake8": "Flake8",
    "mypy": "mypy", "laravel/framework": "Laravel", "rails": "Rails"}
ENTRY = re.compile(r"(?:^|/)(?:manage|main|app|bot|run|server|wsgi|asgi|celery|worker|__main__)\.py$|(?:^|/)(?:index|server|app|main|bot)\.[jt]s$"
                   r"|(?:^|/)main\.go$")
TEST_FILE = re.compile(r"(?:^|/)(?:test_[^/]+\.py|[^/]+_test\.(?:py|go)|tests\.py|[^/]+\.(?:test|spec)\.[jt]sx?)$|(?:^|/)tests?/[^/]+\.(?:py|[jt]sx?|php|rb)$")
CHECK_CONFIG = re.compile(
    r"(?:^|/)(?:pytest\.ini|tox\.ini|conftest\.py|\.coveragerc|jest\.config\.[\w.]+|vitest\.config\.[\w.]+|playwright\.config\.[\w.]+"
    r"|\.flake8|ruff\.toml|\.ruff\.toml|\.pylintrc|mypy\.ini|setup\.cfg|\.eslintrc[\w.]*|eslint\.config\.[\w.]+|\.prettierrc[\w.]*"
    r"|\.editorconfig|\.pre-commit-config\.yaml|tsconfig\.json|phpunit\.xml[\w.]*|\.rubocop\.yml)$")
CI_FILE = re.compile(r"^\.github/workflows/[^/]+\.ya?ml$|^\.gitlab-ci\.yml$|^bitbucket-pipelines\.yml$|^\.circleci/config\.yml$"
                     r"|^Jenkinsfile$|^\.drone\.yml$|^azure-pipelines\.yml$")
DEPLOY_FILE = re.compile(
    r"(?:^|/)(?:deploy[\w.-]*\.(?:sh|py|ya?ml)|Dockerfile[\w.-]*|(?:docker-)?compose[\w.-]*\.ya?ml|Procfile|fly\.toml|vercel\.json"
    r"|netlify\.toml|railway\.(?:json|toml)|render\.yaml|app\.yaml|serverless\.ya?ml|Caddyfile|supervisord?\.conf|ecosystem\.config\.[\w.]+"
    r"|playbook[\w.-]*\.ya?ml|[^/]+\.service|nginx[\w.-]*\.conf|crontab[\w.-]*)$")
DEPLOY_WORD = re.compile(r"\b(deploy\w*|ssh|rsync|scp|docker push|kubectl|helm|flyctl|vercel|netlify|heroku|appleboy|webhook)\b", re.I)
DOCUMENT = re.compile(r"^(?:README[\w.-]*|CLAUDE\.md|AGENTS\.md|\.cursorrules|CONTRIBUTING[\w.-]*|CHANGELOG[\w.-]*|LICENSE[\w.-]*)$", re.I)
SETTING = re.compile(
    r"os\.environ(?:\.get)?\s*[\[(]\s*[\"']([A-Z][A-Z0-9_]+)|os\.getenv\(\s*[\"']([A-Z][A-Z0-9_]+)|\b(?:env|config)(?:\.\w+)?\(\s*[\"']([A-Z][A-Z0-9_]+)"
    r"|process\.env\.([A-Z][A-Z0-9_]+)|process\.env\[[\"']([A-Z][A-Z0-9_]+)|os\.Getenv\(\"([A-Z][A-Z0-9_]+)")
HOST = re.compile(r"https?://([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[a-z]{2,})")
NO_HOST = re.compile(r"(?:^|\.)(?:example\.(?:com|org)|localhost|w3\.org|schemas?\.\w+\.\w+|json-schema\.org|mozilla\.org|python\.org|npmjs\.(?:com|org)|pypi\.org)$")
RISKS = (
    ("money", r"\b(?:payments?|invoices?|billing|refund|balance|price|amount|tariff|stripe|paypal|yookassa|yoomoney|robokassa|cloudpayments|tinkoff|acquiring|pre_checkout|successful_payment)\b|оплат|плат[её]ж"),
    ("access and secrets", r"\b(?:password|passwd|api_?key|secret_key|permission\w*|is_admin|is_staff|is_superuser|login_required|authenticate|jwt|oauth)\b"),
    ("messages to real people", r"\b(?:send_message|send_photo|send_document|send_mail|sendmail|smtplib|send_sms|broadcast|mailing|newsletter)\b|\.answer\(|\.reply\("),
    ("deleting or overwriting in bulk", r"\.delete\(\)|\bDELETE FROM\b|\bDROP TABLE\b|\bTRUNCATE\b|\brmtree\b|\bbulk_(?:update|create)\b"),
    ("background work on shared data", r"\b(?:celery|shared_task|apscheduler|crontab|threading|multiprocessing|create_task|select_for_update|atomic)\b"),
    ("what strangers supply", r"\b(?:upload\w*|download\w*|subprocess|pickle|os\.system)\b|\beval\(|\bexec\("),
)
MASK = re.compile(r"(?i)((?:pass|token|secret|(?<![a-z])key)\w*\s*[=:]\s*|--?[\w-]*(?:pass|token|secret|key)[\w-]*[ =])\S+")
KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36,}|\bsk-[A-Za-z0-9_-]{20,}|\b\d{8,10}:[A-Za-z0-9_-]{35}\b")


def safe(line: str) -> str:
    """A line that may be printed: no password in a link, no value behind a word that names a secret, no key."""
    line = re.sub(r"//[^/@\s]+@", "//", line.strip())
    return KEY.sub("***", MASK.sub(r"\1***", line))[:160]


class Project:
    def __init__(self, folder: Path):
        top = self.git_at(folder, "rev-parse", "--show-toplevel")
        if not top or (Path(top).resolve() == ROOT and folder != ROOT):
            raise SystemExit(f"facts: {folder} is not a git repository of its own")
        self.top = Path(top)
        self.files = [name for name in self.git("ls-files", "-z").split("\0") if name]
        self.texts: dict[str, str] = {}

    @staticmethod
    def git_at(folder: Path, *args: str) -> str:
        try:
            done = subprocess.run(["git", "-C", str(folder), "-c", "core.quotePath=false", *args], capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return done.stdout.strip("\n") if done.returncode == 0 else ""

    def git(self, *args: str) -> str:
        return self.git_at(self.top, *args)

    def read(self, name: str) -> str:
        """The text of a tracked file; empty for a secrets file, a binary one, a huge one and one that is gone."""
        if name not in self.texts:
            text = ""
            if not SECRET.search(name) and len(self.texts) < MAX_FILES:
                try:
                    data = (self.top / name).read_bytes()[:MAX_BYTES + 1]
                    if len(data) <= MAX_BYTES and b"\0" not in data[:4000]:
                        text = data.decode("utf-8", "replace")
                except OSError:
                    pass
            self.texts[name] = text
        return self.texts[name]

    def named(self, pattern: "re.Pattern[str]") -> list[str]:
        return [name for name in self.files if pattern.search(name)]

    def code(self) -> list[str]:
        return [n for n in self.files if Path(n).suffix.lower() in LANGUAGES and not SKIP.search(n) and not SECRET.search(n)]


def table(text: str, header: str) -> list[str]:
    """The lines of one [header] table of a TOML or INI file."""
    found = re.search(rf"^\[{re.escape(header)}\][ \t]*\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
    return [line.strip() for line in found.group(1).splitlines() if line.strip() and not line.strip().startswith("#")] if found else []


def dependencies(name: str, text: str) -> list[str]:
    base, found = name.rsplit("/", 1)[-1], []
    if base.endswith(".txt"):
        found = [m.group(0) for m in (re.match(r"[A-Za-z0-9][A-Za-z0-9_.-]*", line.strip()) for line in text.splitlines()) if m]
    elif base == "pyproject.toml":
        for block in re.findall(r"dependencies\s*=\s*\[(.*?)\]", text, re.S):
            found += [m for m in re.findall(r"[\"']\s*([A-Za-z0-9][A-Za-z0-9_.-]*)", block)]
        found += [line.split("=")[0].strip() for line in table(text, "tool.poetry.dependencies")]
    elif base == "Pipfile":
        found = [line.split("=")[0].strip().strip("\"'") for line in table(text, "packages") + table(text, "dev-packages")]
    elif base in ("package.json", "composer.json"):
        try:
            data = json.loads(text)
            keys = ("dependencies", "devDependencies") if base == "package.json" else ("require", "require-dev")
            found = [dep for key in keys for dep in (data.get(key) or {})]
        except (ValueError, AttributeError):
            pass
    elif base == "go.mod":
        found = re.findall(r"^\s*(?:require\s+)?([\w.-]+\.[\w.-]+/[\w./-]+)\s+v", text, re.M)
    elif base == "Cargo.toml":
        found = [line.split("=")[0].strip() for line in table(text, "dependencies")]
    elif base == "Gemfile":
        found = re.findall(r"^\s*gem\s+[\"']([\w-]+)", text, re.M)
    return [dep for dep in dict.fromkeys(found) if dep.lower() not in ("python", "php")]


def repository(p: Project) -> list[str]:
    branch = p.git("branch", "--show-current") or "(no branch: a detached HEAD)"
    remote = safe(p.git("config", "--get", "remote.origin.url")) or "none"
    heads = [re.sub(r"^refs/(?:heads|remotes)/", "", b) for b in p.git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").splitlines()
             if not b.endswith("/HEAD")]
    lines = [f"- Folder: {p.top.as_posix()}", f"- Branch checked out: {branch}", f"- Remote origin: {remote}",
             f"- Branches ({len(heads)}): {', '.join(heads[:12])}{' ...' if len(heads) > 12 else ''}"]
    count = p.git("rev-list", "--count", "HEAD")
    if not count:
        return lines + ["- No commit yet"]
    first = p.git("log", "--reverse", "--format=%ad", "--date=short").split("\n", 1)[0]
    authors = len(set(p.git("log", "--format=%ae").splitlines()))
    lines.append(f"- Commits: {count}, from {first} to {p.git('log', '-1', '--format=%ad', '--date=short')}, {authors} author addresses, "
                 f"{len(p.git('log', '--since=90 days ago', '--format=%h').split())} in the last 90 days")
    tags = p.git("tag", "--sort=-creatordate").splitlines()
    lines.append(f"- Tags: {', '.join(tags[:3]) + (' ...' if len(tags) > 3 else '') if tags else 'none'}")
    changed = [line for line in p.git("status", "--porcelain").splitlines() if line.strip()]
    lines.append(f"- Working tree: {len(changed)} changed or untracked files" if changed else "- Working tree: clean")
    subjects = p.git("log", "-30", "--no-merges", "--format=%s").splitlines()
    if subjects:
        cyrillic = sum(bool(re.search("[а-яА-ЯёЁ]", s)) for s in subjects)
        prefixed = sum(bool(re.match(r"[a-z]+(\([^)]*\))?!?: ", s)) for s in subjects)
        capital = sum(s[:1].isupper() for s in subjects)
        lines.append(f"- Commit messages, last {len(subjects)}: {cyrillic} with Cyrillic, {prefixed} with a prefix like `fix:`, "
                     f"{capital} start with a capital, typical length {sorted(map(len, subjects))[len(subjects) // 2]}")
    lines.append("- Last commits:")
    return lines + ["  - " + safe(line) for line in p.git("log", "-10", "--format=%ad %s", "--date=short").splitlines()]


def size(p: Project) -> list[str]:
    by_language, by_folder, big = Counter(), {}, []
    for name in p.code():
        count = p.read(name).count("\n")
        by_language[LANGUAGES[Path(name).suffix.lower()]] += count
        folder = by_folder.setdefault(name.split("/", 1)[0] + "/" if "/" in name else "(top)", [0, 0])
        folder[0], folder[1] = folder[0] + 1, folder[1] + count
        big.append((count, name))
    lines = [f"- Tracked files: {len(p.files)}; lines of code: {sum(by_language.values())}",
             "- By language: " + (", ".join(f"{name} {count}" for name, count in by_language.most_common(8)) or "no code file known here"),
             "- By folder (code files, lines): " + ", ".join(f"{name} ({files}, {count})" for name, (files, count)
                                                              in sorted(by_folder.items(), key=lambda item: -item[1][1])[:14])]
    return lines + ["- Largest files: " + ", ".join(f"{name} ({count})" for count, name in sorted(big, reverse=True)[:10])]


def stack(p: Project) -> list[str]:
    lines, known = [], {}
    for name in p.named(MANIFEST):
        if SKIP.search(name):
            continue
        found = dependencies(name, p.read(name))
        known.update({KNOWN[dep.lower()]: 1 for dep in found if dep.lower() in KNOWN})
        lines.append(f"- `{name}`: {len(found)} packages" + (": " + ", ".join(found[:30]) + (" ..." if len(found) > 30 else "") if found else ""))
    locks = [n for n in p.files if re.search(r"(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock|Pipfile\.lock|composer\.lock|Cargo\.lock|go\.sum)$", n)]
    lines.append("- Lock files: " + (", ".join(locks) or "none: the versions are not pinned by a lock file"))
    versions = [f"`{n}`: {safe(p.read(n).strip().splitlines()[0])}" for n in p.files
                if n.rsplit("/", 1)[-1] in (".python-version", "runtime.txt", ".nvmrc", ".node-version", ".tool-versions") and p.read(n).strip()]
    versions += [f"`{n}`: {safe(line)}" for n in p.files if n.rsplit("/", 1)[-1].startswith("Dockerfile")
                 for line in p.read(n).splitlines() if line.startswith("FROM ")]
    if versions:
        lines.append("- Versions named: " + "; ".join(versions[:6]))
    return ["- What the packages say: " + (", ".join(known) or "nothing this script knows")] + (lines or ["- No manifest found"])


def compose_services(text: str) -> list[str]:
    found, inside, indent, service = [], False, None, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        depth = len(line) - len(line.lstrip())
        if depth == 0:
            inside, indent, service = line.startswith("services:"), None, None
        elif inside:
            indent = depth if indent is None else indent
            if depth == indent and line.rstrip().endswith(":"):
                service = line.strip()[:-1]
                found.append(service)
            elif service and re.match(r"\s+(image|command|entrypoint):\s*\S", line):
                found[-1] += " [" + safe(line) + "]"
    return found


def entries(p: Project) -> list[str]:
    lines = []
    mains = [n for n in p.code() if n.endswith(".py") and re.search(r"if __name__ == [\"']__main__[\"']", p.read(n))]
    named = [n for n in p.named(ENTRY) if not SKIP.search(n) and n.count("/") <= 3]
    lines.append("- Files that look like a start: " + (", ".join(dict.fromkeys(named + mains)) or "none found by name"))
    for name in p.files:
        base, text = name.rsplit("/", 1)[-1], ""
        if SKIP.search(name):
            continue
        if base == "package.json":
            try:
                scripts = json.loads(p.read(name)).get("scripts") or {}
            except (ValueError, AttributeError):
                scripts = {}
            if scripts:
                lines.append(f"- `{name}` scripts: " + "; ".join(f"{key}: {safe(str(value))}" for key, value in list(scripts.items())[:15]))
        elif base in ("Makefile", "makefile", "justfile"):
            targets = re.findall(r"^([A-Za-z][\w-]*):(?!=)", p.read(name), re.M)
            lines.append(f"- `{name}` targets: " + ", ".join(dict.fromkeys(targets)))
        elif base == "Procfile":
            lines.append(f"- `{name}`: " + "; ".join(safe(line) for line in p.read(name).splitlines() if line.strip()))
        elif base.startswith("Dockerfile"):
            text = "; ".join(safe(line) for line in p.read(name).splitlines() if re.match(r"(CMD|ENTRYPOINT|EXPOSE)\b", line))
            lines.append(f"- `{name}`: {text or 'no CMD or ENTRYPOINT line'}")
        elif re.fullmatch(r"(?:docker-)?compose[\w.-]*\.ya?ml", base):
            lines.append(f"- `{name}` services: " + ("; ".join(compose_services(p.read(name))) or "none read"))
        elif base.endswith(".service"):
            lines.append(f"- `{name}`: " + "; ".join(safe(line) for line in p.read(name).splitlines() if line.startswith(("ExecStart", "User", "WorkingDirectory"))))
        elif base.endswith(".sh") and name.count("/") <= 1:
            comment = next((line.lstrip("# ").strip() for line in p.read(name).splitlines()[1:6] if line.startswith("#") and line.strip("# ")), "")
            lines.append(f"- `{name}`" + (": " + safe(comment) if comment else ""))
    return lines


def tests(p: Project) -> list[str]:
    files = [n for n in p.named(TEST_FILE) if not SKIP.search(n) and not n.endswith(("__init__.py", "conftest.py"))]
    cases = sum(len(re.findall(r"^\s*(?:async\s+)?def test_|^\s*(?:it|test)\(|^func Test", p.read(n), re.M)) for n in files)
    folders = Counter(n.rsplit("/", 1)[0] if "/" in n else "(top)" for n in files)
    lines = [f"- Test files: {len(files)}, about {cases} tests" + (": " + ", ".join(f"{name} ({count})" for name, count in folders.most_common(8)) if files else
                                                                   ". The project has no tests this script can see")]
    configs = [n for n in p.named(CHECK_CONFIG) if not SKIP.search(n)]
    lines.append("- Config of tests, lint, format and types: " + (", ".join(configs) or "none"))
    tools = [tool for tool in ("pytest", "ruff", "black", "isort", "mypy", "flake8", "pylint") if any(
        re.search(rf"^\[tool\.{tool}\b|^\[{tool}\]|^\[tool:{tool}\]", p.read(n), re.M) for n in p.files if n.rsplit("/", 1)[-1] in ("pyproject.toml", "setup.cfg", "tox.ini"))]
    if tools:
        lines.append("- Tools with a section in pyproject.toml, setup.cfg or tox.ini: " + ", ".join(tools))
    if any(n.endswith(".pre-commit-config.yaml") for n in configs):
        lines.append("- The project uses pre-commit: a fresh clone has its hooks only after `pre-commit install`")
    return lines


def ci_and_deploy(p: Project) -> list[str]:
    lines, starts = [], []
    for name in p.named(CI_FILE):
        text = p.read(name)
        triggers = [word for word in ("push", "pull_request", "workflow_dispatch", "schedule", "release", "tags") if re.search(rf"\b{word}\b", text)]
        words = sorted({word.lower() for word in DEPLOY_WORD.findall(text)})
        branches = sorted(set(re.findall(r"branches:\s*\[?\s*[\"']?([\w./-]+)", text)))
        lines.append(f"- `{name}`: triggers {', '.join(triggers) or 'not read'}" + (f"; branches {', '.join(branches)}" if branches else "")
                     + (f"; deploy words: {', '.join(words)}" if words else ""))
        if words and ("push" in triggers or not name.startswith(".github/")):
            starts.append(name)
    deploy = [n for n in p.named(DEPLOY_FILE) if not SKIP.search(n) and not CI_FILE.search(n)]
    lines.append("- Deploy files: " + (", ".join(deploy[:20]) or "none found by name"))
    lines.append("- A PUSH MAY START A DEPLOY: " + ", ".join(starts) + ". Read these files before the push rule is proposed" if starts else
                 "- No CI file here deploys on a push. A webhook or a timer on the server that pulls cannot be seen from here: unknown")
    return (lines if p.named(CI_FILE) else ["- CI files: none"] + lines)


def data(p: Project) -> list[str]:
    folders: dict[str, list[str]] = {}
    for name in p.files:
        found = re.match(r"(.*(?:^|/)(?:migrations|alembic/versions|db/migrate|prisma/migrations))/(.+)", name)
        if found and not SKIP.search(name) and not found.group(2).endswith("__init__.py"):
            folders.setdefault(found.group(1), []).append(found.group(2).split("/")[0])
    lines = [f"- Migrations: `{folder}/` {len(set(names))}, the last one {sorted(set(names))[-1]}" for folder, names in sorted(folders.items())]
    models = [n for n in p.files if re.search(r"(?:^|/)(?:models\.py|models/[^/]+\.py|schema\.prisma|[^/]+\.sql|entities/[^/]+\.[jt]s)$", n)
              and not SKIP.search(n) and "/migrations/" not in n and not n.endswith("__init__.py")]
    lines.append("- Files that describe data: " + (", ".join(models[:15]) + (" ..." if len(models) > 15 else "") or "none found by name"))
    stores = [n for n in p.files if re.search(r"\.(?:sqlite3?|db)$", n)]
    if stores:
        lines.append("- A DATABASE FILE IS TRACKED IN GIT: " + ", ".join(stores[:5]))
    return lines if folders else ["- Migrations: none found"] + lines


def settings(p: Project) -> list[str]:
    lines, listed = [], set()
    for name in p.named(EXAMPLE):
        names = re.findall(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", p.read(name), re.M)
        listed.update(names)
        lines.append(f"- `{name}`, names only: " + (", ".join(names) or "no name read"))
    used, where = set(), Counter()
    for name in p.code():
        found = {group for groups in SETTING.findall(p.read(name)) for group in groups if group}
        used.update(found)
        if found:
            where[name] = len(found)
    if not p.named(EXAMPLE):
        lines.append("- No example file of the settings (.env.example and the like)")
    lines.append("- Settings are read in: " + (", ".join(f"{name} ({count})" for name, count in where.most_common(6)) or "no place found by pattern"))
    missing = sorted(used - listed)
    if missing:
        lines.append(f"- Names read in the code and in no example file ({len(missing)}): " + ", ".join(missing[:40]) + (" ..." if len(missing) > 40 else ""))
    tracked = [n for n in p.files if SECRET.search(n)]
    lines.append("- SECRETS FILES TRACKED IN GIT (not opened): " + ", ".join(tracked[:10]) if tracked else "- No secrets file is tracked")
    status = [line for line in p.git("status", "--porcelain", "--ignored").splitlines() if line[:2] in ("??", "!!") and SECRET.search(line[3:].strip('"'))]
    if status:
        lines.append("- SETTINGS FILES IN THE FOLDER, not tracked (not opened): " + ", ".join(line[3:] for line in status[:10])
                     + ". The programs load them: what is started here runs with these settings, see the card's Live and test")
    bare = [line[3:] for line in status if line[:2] == "??"]
    if bare:
        lines.append("- NOT IGNORED BY THE PROJECT: " + ", ".join(bare[:10]) + ". Each needs a line in .git/info/exclude, or the next task cannot start")
    if not status:
        lines.append("- No settings file stands in the folder: the product cannot be started here with its own settings yet")
    return lines


def outside(p: Project) -> list[str]:
    hosts = Counter()
    for name in p.files:
        if (Path(name).suffix.lower() in LANGUAGES or Path(name).suffix.lower() in CONFIG) and not SKIP.search(name):
            hosts.update({host.lower() for host in HOST.findall(p.read(name)) if not NO_HOST.search(host.lower())})
    return ["- Hosts named in code and config (files): " + (", ".join(f"{host} ({count})" for host, count in hosts.most_common(16)) or "none")]


def risks(p: Project) -> list[str]:
    lines = ["| Sign | Files | Where the words stand most (hits) |", "|---|---|---|"]
    for sign, pattern in RISKS:
        hits = Counter()
        for name in p.code():
            if not TEST_FILE.search(name) and "/migrations/" not in name:
                count = len(re.findall(pattern, p.read(name), re.I))
                if count:
                    hits[name] = count
        lines.append(f"| {sign} | {len(hits)} | {', '.join(f'{name} ({count})' for name, count in hits.most_common(6)) or 'none'} |")
    return lines + ["", "Words, not findings: a hit says where to look first."]


def documents(p: Project) -> list[str]:
    found = [f"`{n}` ({p.read(n).count(chr(10))} lines)" for n in p.files if "/" not in n and DOCUMENT.match(n)]
    nested = [n for n in p.files if "/" in n and n.rsplit("/", 1)[-1] in ("CLAUDE.md", "AGENTS.md", "README.md") and not SKIP.search(n)]
    docs = [n for n in p.files if n.startswith(("docs/", "doc/"))]
    notes = Counter()
    for name in p.code():
        count = len(re.findall(r"\b(?:TODO|FIXME|HACK|XXX)\b", p.read(name)))
        if count:
            notes[name] = count
    lines = ["- At the top: " + (", ".join(found) or "no README, no rules file")]
    if nested:
        lines.append("- Deeper: " + ", ".join(nested[:10]))
    if docs:
        lines.append(f"- `{docs[0].split('/')[0]}/`: {len(docs)} files")
    return lines + [f"- TODO, FIXME and the like: {sum(notes.values())}" + (" (" + ", ".join(f"{n} {c}" for n, c in notes.most_common(4)) + ")" if notes else "")]


def nested(p: Project) -> list[str]:
    lines = []
    for name in p.named(MANIFEST):
        if "/" in name and not SKIP.search(name) and not re.match(r"requirements/", name):
            folder = name.rsplit("/", 1)[0]
            if folder.endswith("/requirements"):
                continue
            inside = [n for n in p.code() if n.startswith(folder + "/")]
            lines.append(f"- `{folder}/` has its own `{name.rsplit('/', 1)[-1]}`: {len(inside)} code files, {sum(p.read(n).count(chr(10)) for n in inside)} lines")
    modules = re.findall(r"path\s*=\s*(\S+)", p.read(".gitmodules")) if ".gitmodules" in p.files else []
    if modules:
        lines.append("- Git submodules: " + ", ".join(modules))
    return lines or ["- None: one manifest at the top, no submodule"]


SECTIONS = (("Repository", repository), ("Size", size), ("Stack", stack), ("Entry points and commands", entries),
            ("Tests and checks", tests), ("CI and deploy", ci_and_deploy), ("Data", data), ("Settings", settings),
            ("Outside services", outside), ("Risk signs", risks), ("Documents and rules of the project", documents), ("Nested parts", nested))


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    parser = argparse.ArgumentParser(prog="facts.py", description="The cheap facts about an existing project; details: the head of this file.")
    parser.add_argument("--dir", default="product", help="folder of the project, from the working folder")
    name = parser.parse_args(argv).dir
    inside = (ROOT / "local" / "inside").is_file()  # written by lane.py link: the project is the folder around this setup
    folder = ROOT.parent if inside and name.strip("/\\") == "product" else (ROOT / name).resolve()
    if not folder.is_dir():
        print(f"facts: no folder {folder}")
        return 1
    project = Project(folder)
    print("# Facts, collected by a script: a start for the reader, every line still to be confirmed in the code")
    for title, section in SECTIONS:
        print(f"\n## {title}")
        try:
            print("\n".join(section(project)))
        except Exception as error:  # one broken part must not hide the others
            print(f"- NOT COLLECTED: {type(error).__name__}: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
