#!/bin/sh
# Runs a Python script of this setup with the first Python 3.8+ that really works on this machine.
#   sh .claude/scripts/py.sh .claude/scripts/kb_lint.py [arguments]
# Why: on Windows `python3` is often a Microsoft Store stub that only prints a line and exits with 49.
# Always isolated (-I) and in UTF-8 mode, so that files read the same under every system code page.
# Exit code: that of the script; 127 when no working Python is found.
case "${OS:-}" in
  Windows_NT) candidates="python py python3" ;;
  *) candidates="python3 python" ;;
esac
# A Python 3 installed in its own folder is taken without a trial start: hooks call this script for every command.
case "$(command -v python 2>/dev/null)" in
  */WindowsApps/*) ;;
  */Python3[89]/python* | */Python3[1-9][0-9]/python*) exec python -X utf8 -I "$@" ;;
esac
for name in $candidates; do
  if "$name" -I -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$name" -X utf8 -I "$@"
  fi
done
echo "py.sh: no working Python 3.8+ found (tried: $candidates). Install Python and put it on PATH." >&2
exit 127
