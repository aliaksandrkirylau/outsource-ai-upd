#!/bin/sh
# Entry of the commit check, wired in .claude/settings.json (PreToolUse, Bash and PowerShell).
# A command that names no git commit and no git push leaves here with 0, before any Python starts.
# Otherwise the event goes unchanged to commit_check.py. Fail closed: Claude Code blocks a call only on
# exit code 2, so every result other than 0 (no Python, a crash, a missing file) becomes 2.
event=  # read by the shell itself: on Windows every started program costs a tenth of a second
while IFS= read -r line; do
  event="$event$line
"
done
event="$event$line"
case $event in
  *[gG][iI][tT]*) ;;
  *) exit 0 ;;
esac
case $event in
  *commit* | *push*) ;;
  *) exit 0 ;;
esac
hooks=${0%/*}
printf '%s' "$event" | sh "$hooks/../scripts/py.sh" "$hooks/commit_check.py"
code=$?
[ "$code" -eq 0 ] && exit 0
[ "$code" -eq 2 ] || echo "Commit check could not run (exit code $code), so this git command is blocked. Do not work around it: run 'sh .claude/scripts/py.sh .claude/scripts/setup_check.py', repair what it names (127: install Python 3.8+ and put it on PATH), then try again." >&2
exit 2
