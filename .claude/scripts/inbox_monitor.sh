#!/bin/bash
# One pass of the inbox monitor (.claude/agents/inbox-monitor.md), started by launchd every 30 minutes.
# Runs only on working days between 09:00 and 19:00 local time; `--now` skips that check (manual test).
# The agent reads Slack and Teams and writes kb/inbox/, kb/sent-messages.md, kb/comms/ and local/inbox-monitor/.
# This script shows a macOS banner for urgent items and once a day when a pass failed.
# Log: local/inbox-monitor/runs.log.

set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
STATE="$ROOT/local/inbox-monitor"
LOG="$STATE/runs.log"
LOCK="$STATE/lock"
ALERT="$STATE/alert-new.txt"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
# Claude.ai connectors load only under the subscription login: no API key or token variables.
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN CLAUDE_CODE_USE_BEDROCK CLAUDE_CODE_USE_VERTEX

mkdir -p "$STATE"
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }

banner() {  # banner <title> <text>
  local text
  text="$(printf '%s' "$2" | tr -d '"\\' | cut -c1-200)"
  /usr/bin/osascript -e "display notification \"$text\" with title \"$1\"" >/dev/null 2>&1
}

if [ "${1:-}" != "--now" ]; then
  day="$(date +%u)"; hour="$(date +%H)"
  if [ "$day" -gt 5 ] || [ "$hour" -lt 9 ] || [ "$hour" -ge 19 ]; then
    exit 0
  fi
fi

# One pass at a time; a lock older than 50 minutes is left from a crashed pass.
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +50 2>/dev/null)" ]; then
    rmdir "$LOCK" 2>/dev/null; mkdir "$LOCK" 2>/dev/null || exit 0
  else
    log "skipped: another pass is running"
    exit 0
  fi
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

cd "$ROOT" || exit 1
log "start"
now="$(date '+%Y-%m-%d %H:%M %Z')"
claude -p --agent inbox-monitor --model sonnet --max-turns 80 --max-budget-usd 2 \
  "Run one inbox monitor pass now. Current local time: $now." >> "$LOG" 2>&1 &
pid=$!
( sleep 1500; kill "$pid" 2>/dev/null ) &
watchdog=$!
wait "$pid"; code=$?
kill "$watchdog" 2>/dev/null
log "end, exit $code"

if [ -s "$ALERT" ]; then
  count="$(grep -c . "$ALERT")"
  first="$(head -n 1 "$ALERT" | cut -d'|' -f3-5)"
  banner "Inbox: $count urgent" "$first"
  cat "$ALERT" >> "$STATE/alerts.log"
  rm -f "$ALERT"
fi

if [ "$code" -ne 0 ]; then
  marker="$STATE/failed-$(date +%Y-%m-%d)"
  if [ ! -e "$marker" ]; then
    touch "$marker"
    banner "Inbox monitor failed" "Exit $code. See local/inbox-monitor/runs.log"
  fi
fi
exit 0
