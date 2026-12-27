#!/usr/bin/env python3
"""Tests of facts.py: sh .claude/scripts/py.sh .claude/scripts/test_facts.py

One temporary working folder with a copy of the script and a small project in product/: a bot with payments, a
nested part, a workflow that deploys on a push, a tracked and an untracked secrets file. Nothing is left behind.
Prints `facts tests: N of N passed`; exit code 1 when a test fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
           GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_EMAIL="test@example.com")
FILES = {
    "requirements.txt": "Django==5.0\naiogram>=3\ncelery[redis]\n# a comment\n-r other.txt\n",
    "manage.py": "import os\nif __name__ == '__main__':\n    print(os.environ['BOT_TOKEN'], os.getenv('HIDDEN_NAME'))\n",
    "bot/pay.py": "def refund(payment):\n    payment.delete()\n    return bot.send_message(1, 'x')\n",
    "bot/tests/test_pay.py": "def test_refund():\n    assert True\n",
    "bot/migrations/0001_initial.py": "x = 1\n",
    "bot/migrations/0002_price.py": "x = 2\n",
    "sync/requirements.txt": "requests\n",
    "sync/main.py": "import requests\nrequests.get('https://api.partner.example.net/v1')\n",
    ".env.example": "BOT_TOKEN=put-it-here\nDATABASE_URL=postgres://user:example-password@db/app\n",
    "config/.env.production": "BOT_TOKEN=tracked-value-1\n",
    ".gitignore": ".env\n",
    ".github/workflows/deploy.yml": "on:\n  push:\n    branches: [master]\njobs:\n  go:\n    steps:\n      - run: ssh host ./deploy.sh\n",
    "docker-compose.yml": "services:\n  bot:\n    command: python -m bot --token=compose-value-2\n  db:\n    image: postgres:15\n",
    "deploy.sh": "#!/bin/sh\n# Brings the new version to the server\necho go\n",
    "README.md": "# Demo\n",
}


def collect(temp):
    root = Path(temp).resolve() / "work"
    product = root / "product"
    (root / ".claude" / "scripts").mkdir(parents=True)
    shutil.copy(str(HERE / "facts.py"), str(root / ".claude" / "scripts"))
    for name, text in FILES.items():
        (product / name).parent.mkdir(parents=True, exist_ok=True)
        (product / name).write_bytes(text.encode("utf-8"))

    def git(*args):
        done = subprocess.run(["git", *args], cwd=str(product), env=ENV, capture_output=True, encoding="utf-8")
        assert done.returncode == 0, done.stderr

    git("init", "-q", "-b", "master")
    git("add", "-A")
    git("commit", "-q", "-m", "fix: оплата счета")
    git("config", "remote.origin.url", "https://someone:remote-value-3@example.com/demo.git")
    (product / ".env").write_bytes(b"BOT_TOKEN=untracked-value-4\n")
    done = subprocess.run([sys.executable, "-I", "-B", str(root / ".claude" / "scripts" / "facts.py")], cwd=str(root), env=ENV, capture_output=True)
    return done.returncode, done.stdout.decode("utf-8") + done.stderr.decode("utf-8"), root


def the_facts_of_a_small_project(code, out, root):
    assert code == 0, out
    for part in ("Branch checked out: master", "1 with Cyrillic, 1 with a prefix", "Django, aiogram (Telegram bot), Celery",
                 "`requirements.txt`: 3 packages: Django, aiogram, celery", "manage.py", "Test files: 1, about 1 tests",
                 "A PUSH MAY START A DEPLOY: .github/workflows/deploy.yml", "`bot/migrations/` 2, the last one 0002_price.py",
                 "names only: BOT_TOKEN, DATABASE_URL", "in no example file (1): HIDDEN_NAME", "api.partner.example.net (1)",
                 "`sync/` has its own `requirements.txt`", "`deploy.sh`: Brings the new version to the server", "| money | 1 | bot/pay.py"):
        assert part in out, f"the facts lack {part!r}:\n{out}"


def no_secret_is_printed(code, out, root):
    for value in ("tracked-value-1", "compose-value-2", "remote-value-3", "untracked-value-4", "put-it-here", "example-password"):
        assert value not in out, f"a value was printed: {value}\n{out}"
    for part in ("SECRETS FILES TRACKED IN GIT (not opened): config/.env.production", "SETTINGS FILES IN THE FOLDER, not tracked (not opened): .env",
                 "Remote origin: https://example.com/demo.git", "--token=***"):
        assert part in out, f"the facts lack {part!r}:\n{out}"


def a_folder_without_a_repository_of_its_own(code, out, root):
    (root / "empty").mkdir()
    done = subprocess.run([sys.executable, "-I", "-B", str(root / ".claude" / "scripts" / "facts.py"), "--dir", "empty"], cwd=str(root),
                          env=ENV, capture_output=True, encoding="utf-8")
    assert done.returncode != 0 and "not a git repository" in done.stdout + done.stderr, done.stdout + done.stderr


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tests, failed = (the_facts_of_a_small_project, no_secret_is_printed, a_folder_without_a_repository_of_its_own), 0
    temp = tempfile.mkdtemp(prefix="facts-test-")
    try:
        result = collect(temp)
        for test in tests:
            try:
                test(*result)
            except Exception:
                failed += 1
                print(f"FAIL {test.__name__}\n{traceback.format_exc()}")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    print(f"facts tests: {len(tests) - failed} of {len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
