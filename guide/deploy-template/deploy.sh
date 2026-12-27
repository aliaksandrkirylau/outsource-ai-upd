#!/usr/bin/env bash
# Puts the app on the server. Settings: deploy.env (see deploy.env.example).
# What differs from project to project: deploy/project.sh. The part that runs on the server: deploy/server.sh.
#
#   ./deploy.sh --check      changes nothing, names every problem
#   ./deploy.sh              first deploy and every update; the old version comes back when the new one fails
#   ./deploy.sh --rollback   back to the version before
#   ./deploy.sh --nginx      prints the nginx file for the domain
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=deploy/project.sh
. "$ROOT/deploy/project.sh"
PROBLEMS=0
STEP="start"

DEPLOY_HOST="" DEPLOY_USER="" DEPLOY_SSH_PORT=22 DEPLOY_DOMAIN="" DEPLOY_PATH="" DEPLOY_NAME=""
DEPLOY_APP_PORT="" DEPLOY_PROXY_NETWORK=""

main() {
  trap 'finish $?' EXIT
  cd "$ROOT"
  case "${1:-}" in
    --check) check ;;
    --nginx)
      step "settings"
      read_settings
      print_nginx
      ;;
    --rollback)
      step "settings"
      read_settings
      step "return to the previous version on the server"
      server_script | on_server "$(server_command -s) rollback"
      check_site
      ;;
    "")
      check
      deploy
      check_site
      ;;
    *)
      echo "Usage: ./deploy.sh [--check | --rollback | --nginx]" >&2
      exit 2
      ;;
  esac
}

finish() {
  [ "$1" -eq 0 ] || [ "$1" -eq 2 ] || echo "Stopped at the step: $STEP." >&2
}

step() { STEP=$1; }

problem() {
  echo "PROBLEM: $1" >&2
  PROBLEMS=$((PROBLEMS + 1))
}

read_settings() {
  local file="$ROOT/deploy.env" line name value
  if [ ! -f "$file" ]; then
    problem "there is no deploy.env: copy deploy.env.example to deploy.env and fill it in."
    exit 1
  fi
  while IFS= read -r line || [ -n "$line" ]; do
    line=$(trim "${line#$'\xef\xbb\xbf'}") # Notepad may put a byte order mark before the first name
    case "$line" in "" | "#"*) continue ;; esac
    name=$(trim "${line%%=*}")
    value=$(trim "${line#*=}")
    case "$value" in \"*\" | \'*\') value=${value:1:-1} ;; esac
    case "$name" in
      DEPLOY_HOST | DEPLOY_USER | DEPLOY_SSH_PORT | DEPLOY_DOMAIN | DEPLOY_PATH | DEPLOY_NAME | \
        DEPLOY_APP_PORT | DEPLOY_PROXY_NETWORK) printf -v "$name" '%s' "$value" ;;
      *) problem "deploy.env: unknown line, it starts with '${name:0:30}'." ;;
    esac
  done < "$file"

  # These values become a part of commands on the server, so nothing but plain names passes.
  expect DEPLOY_HOST '^[A-Za-z0-9][A-Za-z0-9.:-]*$' "the address of the server"
  expect DEPLOY_USER '^[A-Za-z_][A-Za-z0-9_.-]*$' "the user on the server"
  expect DEPLOY_SSH_PORT '^[1-9][0-9]{0,4}$' "a port number"
  expect DEPLOY_DOMAIN '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$' \
    "the domain in small Latin letters, without https:// and without a slash"
  expect DEPLOY_PATH '^(/[A-Za-z0-9_-][A-Za-z0-9._-]*){2,}$' "the full path of a folder of its own, such as /opt/myapp"
  expect DEPLOY_NAME '^[a-z0-9][a-z0-9-]*$' "a name in small Latin letters"
  expect DEPLOY_APP_PORT '^[1-9][0-9]{3,4}$' "a port number from 1024 to 65535"
  expect DEPLOY_PROXY_NETWORK '^([A-Za-z0-9][A-Za-z0-9_.-]*)?$' "the name of a Docker network, or empty"
  [ "$PROBLEMS" -eq 0 ] || exit 1
}

trim() {
  local text=$1
  text=${text#"${text%%[![:space:]]*}"}
  printf '%s' "${text%"${text##*[![:space:]]}"}"
}

expect() { # setting, pattern, what is expected
  if [ -z "${!1}" ] && [[ ! "" =~ $2 ]]; then
    problem "deploy.env: $1 is empty ($3)."
  elif [[ ! "${!1}" =~ $2 ]]; then
    problem "deploy.env: $1 does not fit, expected: $3."
  fi
}

check() {
  step "check of the settings"
  read_settings
  echo "ok: the settings are filled in"

  step "check of this computer"
  local tool
  for tool in git ssh curl; do
    command -v "$tool" > /dev/null || problem "this computer has no program $tool."
  done
  [ "$PROBLEMS" -eq 0 ] || exit 1
  echo "ok: here $(git --version), $(ssh -V 2>&1), bash $BASH_VERSION"
  local changes commit
  changes=$(git status --porcelain)
  commit=$(git rev-parse --short=10 HEAD)
  if [ -n "$changes" ]; then
    problem "there are changes without a commit, and only what is in git goes to the server: git status"
  else
    echo "ok: everything is in git, version $commit"
  fi

  step "check of the server"
  local code=0
  server_script | on_server "$(server_command -s) check" || code=$?
  if [ "$code" -eq 255 ]; then
    problem "no connection to the server: ssh -p $DEPLOY_SSH_PORT $DEPLOY_USER@$DEPLOY_HOST"
  elif [ "$code" -ne 0 ]; then
    PROBLEMS=$((PROBLEMS + 1))
  fi
  if [ "$PROBLEMS" -ne 0 ]; then
    echo "The check failed, nothing was changed on the server." >&2
    exit 1
  fi
  echo "The check passed."
}

deploy() {
  step "sending and starting on the server"
  local commit release
  commit=$(git rev-parse --short=10 HEAD)
  release="$(date -u +%Y%m%d-%H%M%S)-$commit"
  echo "Sending version $release."
  # Packed, so that a broken transfer can never pass for a whole one. The new folder must not exist yet.
  git archive --format=tar.gz HEAD "${RELEASE_FILES[@]}" | on_server "umask 022 && cd $DEPLOY_PATH \
&& touch .deploy-folder && mkdir -p releases && mkdir releases/$release && tar -xzf - -C releases/$release \
&& $(server_command "releases/$release/deploy/server.sh") deploy $release" || {
    local code=$?
    [ "$code" -ne 255 ] || echo "The connection broke. The server may have finished alone: in a minute ./deploy.sh --check" >&2
    return 1
  }
}

server_script() { cat "$ROOT/deploy/project.sh" "$ROOT/deploy/server.sh"; } # for bash -s

server_command() { # the script to run; -s reads it from the input
  echo "env DEPLOY_NAME=$DEPLOY_NAME DEPLOY_PATH=$DEPLOY_PATH DEPLOY_DOMAIN=$DEPLOY_DOMAIN" \
    "DEPLOY_HOST=$DEPLOY_HOST DEPLOY_APP_PORT=$DEPLOY_APP_PORT DEPLOY_PROXY_NETWORK=$DEPLOY_PROXY_NETWORK bash $1"
}

on_server() {
  # MSYS_NO_PATHCONV: Git Bash must not turn /opt/... into a Windows path.
  MSYS_NO_PATHCONV=1 ssh -p "$DEPLOY_SSH_PORT" -o ConnectTimeout=15 -o ServerAliveInterval=15 \
    "$DEPLOY_USER@$DEPLOY_HOST" "$1"
}

check_site() {
  step "check of the site from outside"
  local url="https://$DEPLOY_DOMAIN" answer
  if answer=$(curl -sS --max-time 15 "$url$HEALTH_PATH" 2>&1) && [[ "$answer" == *"$HEALTH_TEXT"* ]]; then
    echo "Done: $url"
  else
    echo "WARNING: $APP_TITLE runs on the server, but $url does not answer as expected: ${answer:0:200}" >&2
    echo "Look at the nginx file and the certificate, the steps are in NEXT-STEPS.md. No rollback is needed for this." >&2
  fi
}

print_nginx() {
  local target="proxy_pass http://127.0.0.1:$DEPLOY_APP_PORT;"
  if [ -n "$DEPLOY_PROXY_NETWORK" ]; then
    # Through a variable nginx looks the name up again after every update, and starts also without the app.
    target="resolver 127.0.0.11 valid=10s;
        set \$app http://$DEPLOY_NAME:$APP_INNER_PORT;
        proxy_pass \$app;"
  fi
  cat << END
server {
    listen 80;
    server_name $DEPLOY_DOMAIN;

    location / {
        $target
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
END
}

main "$@"
exit
