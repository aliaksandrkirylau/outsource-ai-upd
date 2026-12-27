#!/usr/bin/env bash
# The part of deploy.sh that runs on the server: check, deploy RELEASE, rollback.
# Touches only $DEPLOY_PATH and the container, the images and the volume named $DEPLOY_NAME.
#
# What differs from project to project stands in project.sh, beside this file.
#
# $DEPLOY_PATH/config/.env        the settings of the app, made by the user, never changed here
# $DEPLOY_PATH/releases/RELEASE/  the files of a version and its release.env; the image has the same tag
# $DEPLOY_PATH/current, previous  the names of the releases
# $DEPLOY_PATH/backups/           the last five copies of the database
set -euo pipefail
# Always "return 0", never a bare "return": inside of the EXIT trap that one gives the code of the failure.

# Through "bash -s" project.sh comes in front of this text; in a release it lies beside it.
# shellcheck source=project.sh
[ -n "${APP_TITLE:-}" ] || . "$(dirname "${BASH_SOURCE[0]}")/project.sh"

: "${DEPLOY_NAME:?}" "${DEPLOY_PATH:?}" "${DEPLOY_DOMAIN:?}" "${DEPLOY_HOST:?}" "${DEPLOY_APP_PORT:?}"
NETWORK=${DEPLOY_PROXY_NETWORK:-}
VOLUME=${DEPLOY_NAME}_data
LOG=$DEPLOY_PATH/deploy.log
KEEP_BACKUPS=5
NEEDED_MB=1500

PROBLEMS=0
STEP="start"
CURRENT=""        # the release that runs now and comes back when something fails
NEW=""            # the release that is being started
OLD_STOPPED=""    # from here on a failure has to bring CURRENT back
NEW_STARTED=""
BACKUP=""
SCHEMA=""

main() {
  export PATH="$PATH:/usr/sbin:/sbin" # Debian leaves them out, "ss" may be there
  umask 022                           # the user of the container has to read what is unpacked and built here
  case "$1" in
    check) check ;;
    deploy)
      begin
      deploy "$2"
      ;;
    rollback)
      begin
      rollback
      ;;
    *) exit 2 ;;
  esac
}

# Output

say() { printf '%s\n' "$*" || true; } # a lost connection must not stop the work half way

step() {
  STEP=$1
  say "- $1"
}

problem() {
  say "PROBLEM: $1"
  PROBLEMS=$((PROBLEMS + 1))
}

logged() { # runs a command; its output is shown only when it fails
  local start
  start=$(wc -l < "$LOG")
  "$@" >> "$LOG" 2>&1 < /dev/null && return 0
  say "Failed: $1 ${2:-}. The end of its output (all of it in $LOG):"
  tail -n "+$((start + 1))" "$LOG" | tail -n 40 || true
  return 1
}

# Check: changes nothing

check() {
  check_tools
  check_folder
  check_room
  if [ "$PROBLEMS" -eq 0 ]; then # the rest asks Docker
    check_names
    check_port
    check_proxy
    check_version
  fi
  check_domain
  check_open_ports
  [ "$PROBLEMS" -eq 0 ]
}

check_tools() {
  local tool version compose
  for tool in docker curl ss flock tar gzip getent; do
    command -v "$tool" > /dev/null || problem "the server has no program $tool."
  done
  command -v docker > /dev/null || return 0
  if ! version=$(docker version -f '{{.Server.Version}}' 2>&1); then
    problem "Docker does not answer the user $(id -un): ${version:0:200}
  If it is a matter of rights, once on the server: sudo usermod -aG docker $(id -un), then sign in again."
  elif ! compose=$(docker compose version --short 2> /dev/null); then
    problem "there is no docker compose of version 2 (package docker-compose-plugin)."
  else
    say "ok: the server has Docker $version, compose $compose"
  fi
}

check_folder() {
  local env=$DEPLOY_PATH/config/.env foreign name missing=""
  if [ ! -d "$DEPLOY_PATH" ]; then
    problem "there is no folder $DEPLOY_PATH. Once on the server:
  sudo install -d -o $(id -un) $DEPLOY_PATH $DEPLOY_PATH/config"
    return 0
  fi
  if [ ! -w "$DEPLOY_PATH" ]; then
    problem "$(id -un) cannot write to $DEPLOY_PATH."
    return 0
  fi
  foreign=$(find "$DEPLOY_PATH" -mindepth 1 -maxdepth 1 ! -name config | sed -n 1,3p)
  if [ ! -e "$DEPLOY_PATH/.deploy-folder" ] && [ -n "$foreign" ]; then
    problem "$DEPLOY_PATH holds something that is not ours, a folder of its own is needed: $foreign"
    return 0
  fi
  if [ ! -f "$env" ]; then
    problem "there is no file $env with the settings: ${REQUIRED_SETTINGS:-none is a must, an empty file is enough}"
  elif [ ! -r "$env" ] || { [ ! -O "$env" ] && [ "$(id -u)" -ne 0 ]; }; then
    problem "the file $env belongs to another user: sudo chown $(id -un) $env"
  else
    for name in $REQUIRED_SETTINGS; do
      grep -Eq "^[[:space:]]*(export[[:space:]]+)?$name[[:space:]]*=[[:space:]]*('[^']|\"[^\"]|[^'\"[:space:]#])" "$env" ||
        missing="$missing $name"
    done
    if [ -n "$missing" ]; then
      problem "not filled in, in $env:$missing"
    else
      say "ok: folder $DEPLOY_PATH, its settings are filled in"
    fi
  fi
}

check_room() {
  local folder free
  for folder in "$(docker info -f '{{.DockerRootDir}}' 2> /dev/null || true)" "$DEPLOY_PATH"; do
    [ -d "$folder" ] || continue
    free=$(df -Pm "$folder" | awk 'NR == 2 { print $4 }')
    if [ "$free" -lt "$NEEDED_MB" ]; then
      problem "too little room on the disk of $folder: $free MB, needed $NEEDED_MB."
    else
      say "ok: the disk of $folder has $free MB free"
    fi
  done
}

check_names() {
  local foreign label
  # Both the container of this name and every container of the compose project of this name.
  foreign=$({
    docker ps -a --filter "name=^/?$DEPLOY_NAME\$" --format '{{.Names}} {{.Label "deploy.folder"}}'
    docker ps -a --filter "label=com.docker.compose.project=$DEPLOY_NAME" --format '{{.Names}} {{.Label "deploy.folder"}}'
  } | awk -v folder="$DEPLOY_PATH" '$2 != folder && !found++ { print $1 }')
  if [ -n "$foreign" ]; then
    problem "the name $DEPLOY_NAME belongs to another project (container $foreign): choose another DEPLOY_NAME."
  fi
  if ! docker volume inspect "$VOLUME" > /dev/null 2>&1; then
    [ ! -s "$DEPLOY_PATH/current" ] ||
      problem "$APP_TITLE is installed, but the volume with its data, $VOLUME, is gone. Was DEPLOY_NAME changed? Put the old one back."
  elif [ ! -s "$DEPLOY_PATH/current" ]; then
    label=$(docker volume inspect -f '{{index .Labels "com.docker.compose.project"}}/{{index .Labels "com.docker.compose.volume"}}' "$VOLUME")
    if [ "$label" = "$DEPLOY_NAME/data" ]; then
      say "WARNING: the volume $VOLUME is left from an earlier installation, its data will be used."
    else
      problem "the volume $VOLUME belongs to another project: choose another DEPLOY_NAME."
    fi
  fi
}

check_port() {
  local free=$DEPLOY_APP_PORT
  if ! is_listening "$DEPLOY_APP_PORT"; then
    say "ok: port $DEPLOY_APP_PORT is free"
  elif [ "$(docker port "$DEPLOY_NAME" $APP_INNER_PORT/tcp 2> /dev/null || true)" = "127.0.0.1:$DEPLOY_APP_PORT" ]; then
    say "ok: port $DEPLOY_APP_PORT is used by $APP_TITLE itself"
  else
    while is_listening "$free"; do free=$((free + 1)); done
    problem "port $DEPLOY_APP_PORT is used by another program, free is $free: DEPLOY_APP_PORT=$free"
  fi
}

is_listening() { [ -n "$(ss -Hltn "sport = :$1")" ]; }

check_proxy() {
  local proxy networks
  proxy=$(docker ps --filter publish=80 --filter publish=443 --format '{{.Names}}' | sed -n 1p)
  if [ -z "$proxy" ]; then
    if ! is_listening 80 && ! is_listening 443; then
      problem "nobody listens on the ports 80 and 443: no nginx found."
    elif [ -n "$NETWORK" ]; then
      problem "nginx runs on the server itself, not in a container: leave DEPLOY_PROXY_NETWORK empty."
    else
      say "ok: nginx runs on the server itself"
    fi
    return 0
  fi
  networks=$(docker inspect -f '{{range $name, $_ := .NetworkSettings.Networks}}{{$name}} {{end}}' "$proxy")
  if [ "$NETWORK" = bridge ] || [ "$networks" = "bridge " ]; then
    problem "the nginx container ($proxy) is only in the common network bridge, which knows no names.
  Give it a network of its own in its compose file and write that into DEPLOY_PROXY_NETWORK."
  elif [ -z "$NETWORK" ]; then
    problem "the ports 80 and 443 belong to the container $proxy: write its network into DEPLOY_PROXY_NETWORK, one of: $networks"
  elif [[ " $networks" != *" $NETWORK "* ]]; then
    problem "the container $proxy is not in the network $NETWORK, its networks: $networks"
  else
    say "ok: nginx runs in the container $proxy, common network $NETWORK"
  fi
}

check_version() {
  local current
  current=$(read_state current)
  if [ -z "$current" ]; then
    say "ok: first installation"
  elif is_healthy "$current"; then
    say "ok: version $current is running"
  else
    say "WARNING: version $current is installed, but it does not answer: docker logs --tail 50 $DEPLOY_NAME"
  fi
}

check_domain() {
  local found own
  found=$(addresses "$DEPLOY_DOMAIN")
  own=" $(hostname -I 2> /dev/null | tr '\n' ' ') $(addresses "$DEPLOY_HOST") "
  if [ -z "$found" ]; then
    problem "the domain $DEPLOY_DOMAIN leads nowhere: add an A record with the address of the server and wait."
    return 0
  fi
  local address
  for address in $found; do
    if [[ "$own" != *" $address "* ]]; then
      say "WARNING: the domain $DEPLOY_DOMAIN leads to $address, the server has:$own. Correct the DNS record, unless a protection service stands between them."
      return 0
    fi
  done
  say "ok: the domain $DEPLOY_DOMAIN leads to this server"
}

addresses() { getent ahosts "$1" 2> /dev/null | awk '{ print $1 }' | sort -u | tr '\n' ' ' || true; }

check_open_ports() {
  local open
  open=$(ss -Hltn 2> /dev/null | awk '$4 !~ /^(127\.|\[::1\])/ { sub(/.*:/, "", $4); print $4 }' | sort -nu | tr '\n' ' ' || true)
  say "for information, ports open to more than the server itself, containers see them too: ${open:-none}"
}

# Deploy and rollback

begin() {
  trap '' HUP PIPE # the connection may break: the work is finished anyway
  mkdir -p "$DEPLOY_PATH/backups"
  exec 9> "$DEPLOY_PATH/deploy.lock"
  if ! flock -n 9; then
    say "Another run of deploy.sh is going on, wait until it ends."
    exit 1
  fi
  trap 'finish $?' EXIT
  step "preparation"
  : > "$LOG"
  # The container reads .env as another user, so the folder keeps strangers out and not the file.
  chmod 700 "$DEPLOY_PATH/config" "$DEPLOY_PATH/backups"
  chmod 644 "$DEPLOY_PATH/config/.env"
  CURRENT=$(read_state current)
}

finish() {
  trap - EXIT
  set +e
  if [ "$1" -ne 0 ]; then
    say "Failed at the step: $STEP."
    [ -z "$OLD_STOPPED" ] || bring_back
  fi
  exit "$1"
}

deploy() {
  local previous
  NEW=$1
  write_settings
  step "building the image, the first time takes some minutes"
  build --pull
  switch
  previous=$(read_state previous)
  # The same code again (new settings, a repaired container): the version before stays the one to go back to.
  if [ -n "$CURRENT" ] && [ "${CURRENT##*-}" != "${NEW##*-}" ]; then
    previous=$CURRENT
  fi
  [ -z "$previous" ] || write_state previous "$previous"
  write_state current "$NEW"
  step "removing old versions and copies"
  remove_old_releases "$previous"
  remove_old_backups
  say "The server runs version $NEW."
}

rollback() {
  NEW=$(read_state previous)
  if [ -z "$NEW" ]; then
    say "There is no previous version to go back to."
    exit 1
  fi
  if ! docker image inspect "$DEPLOY_NAME:$NEW" > /dev/null 2>&1; then
    step "building the image of the previous version"
    build
  fi
  switch
  write_state previous "$CURRENT"
  write_state current "$NEW"
  remove_old_backups
  say "The server runs version $NEW again. The data stayed as it was."
}

write_settings() {
  cat > "$(release_folder "$NEW")/release.env" << END
APP_NAME=$DEPLOY_NAME
APP_RELEASE=$NEW
APP_DIR=$DEPLOY_PATH
APP_PORT=$DEPLOY_APP_PORT
APP_PROXY_NETWORK=$NETWORK
END
}

build() { logged docker build "$@" -t "$DEPLOY_NAME:$NEW" "$(release_folder "$NEW")"; }

switch() { # from CURRENT to NEW
  OLD_STOPPED=yes
  if [ -n "$CURRENT" ]; then
    step "stopping version $CURRENT"
    logged compose "$CURRENT" stop
  fi
  step "copy of the database"
  back_up
  step "starting version $NEW"
  NEW_STARTED=yes
  logged compose "$NEW" up -d
  step "waiting for its answer"
  wait_healthy "$NEW"
  OLD_STOPPED=""
}

back_up() {
  local file code=0
  [ -n "$DATABASE_FILE" ] || return 0
  if ! docker volume inspect "$VOLUME" > /dev/null 2>&1; then
    say "  no database yet, nothing to copy"
    return 0
  fi
  file=$DEPLOY_PATH/backups/data-$(date -u +%Y%m%d-%H%M%S).db
  (umask 077 && database save > "$file.part" 2>> "$LOG") || code=$?
  if [ "$code" -eq 3 ] && [ -z "$CURRENT" ]; then # the exit code for "no database"
    rm -f "$file.part"
    say "  no database yet, nothing to copy"
    return 0
  elif [ "$code" -ne 0 ]; then
    rm -f "$file.part"
    say "  The copy failed, and nothing goes on without it:"
    tail -n 5 "$LOG" || true
    return 1
  fi
  mv "$file.part" "$file"
  BACKUP=$file
  SCHEMA=$(database schema 2>> "$LOG")
  say "  $file"
}

database() { # save, restore or schema of deploy/backup.py, on the data of the app and without network
  docker run --rm -i --network none --user "$APP_UID" --entrypoint python -v "$VOLUME:/data" \
    -v "$(release_folder "$NEW")/deploy/backup.py:/backup.py:ro" \
    "${BACKUP_IMAGE:-$DEPLOY_NAME:$NEW}" /backup.py "$1" "/data/$DATABASE_FILE"
}

bring_back() {
  if [ -n "$NEW_STARTED" ]; then
    say "The last lines of the log of version $NEW:"
    docker logs --tail 40 "$DEPLOY_NAME" 2>&1 < /dev/null || true
    logged compose "$NEW" stop
  fi
  if [ -z "$CURRENT" ]; then
    [ -z "$NEW_STARTED" ] || logged compose "$NEW" down
    say "There is no previous version: $APP_TITLE is stopped, its data is untouched."
    return 0
  fi
  if [ -n "$NEW_STARTED" ] && [ -n "$BACKUP" ] && [ "$(database schema 2>> "$LOG" < /dev/null)" != "$SCHEMA" ]; then
    say "The new version changed the structure of the database, putting the copy back: $BACKUP."
    database restore 2>> "$LOG" < "$BACKUP" || say "THE COPY WAS NOT PUT BACK, it is whole: $BACKUP. Details: $LOG"
  fi
  say "Bringing version $CURRENT back."
  if logged compose "$CURRENT" up -d && wait_healthy "$CURRENT"; then
    say "Version $CURRENT runs again."
  else
    say "VERSION $CURRENT DID NOT START, $APP_TITLE is down: docker logs --tail 50 $DEPLOY_NAME"
  fi
}

compose() { # release, command of docker compose
  local folder files
  folder=$(release_folder "$1")
  files=(-f "$folder/compose.prod.yml")
  [ -z "$(release_value "$1" APP_PROXY_NETWORK)" ] || files+=(-f "$folder/compose.proxy.yml")
  shift
  docker compose -p "$DEPLOY_NAME" --env-file "$folder/release.env" "${files[@]}" "$@"
}

wait_healthy() {
  for _ in {1..30}; do
    if is_healthy "$1"; then
      return 0
    fi
    sleep 2
  done
  say "  no good answer from $HEALTH_PATH within a minute"
  return 1
}

is_healthy() {
  local answer
  answer=$(curl -s --max-time 5 "http://127.0.0.1:$(release_value "$1" APP_PORT)$HEALTH_PATH") || return 1
  [[ "$answer" == *"$HEALTH_TEXT"* ]]
}

remove_old_releases() { # except the previous one
  local folder name
  for folder in "$DEPLOY_PATH"/releases/*/; do
    name=$(basename "$folder")
    # Later ones belong to a run that waits for this one.
    if [[ "$name" =~ ^[0-9]{8}-[0-9]{6}-[0-9a-f]+$ && "$name" < "$NEW" && "$name" != "$1" ]]; then
      docker image rm "$DEPLOY_NAME:$name" >> "$LOG" 2>&1 || true
      rm -rf "$DEPLOY_PATH/releases/$name"
    fi
  done
}

remove_old_backups() {
  local file
  find "$DEPLOY_PATH/backups" -maxdepth 1 -name 'data-*.db' | sort -r | tail -n "+$((KEEP_BACKUPS + 1))" |
    while IFS= read -r file; do rm -f "$file"; done
}

release_folder() { echo "$DEPLOY_PATH/releases/$1"; }

release_value() { sed -n "s/^$2=//p" "$(release_folder "$1")/release.env"; }

read_state() { cat "$DEPLOY_PATH/$1" 2> /dev/null || true; }

write_state() {
  echo "$2" > "$DEPLOY_PATH/$1.new"
  mv "$DEPLOY_PATH/$1.new" "$DEPLOY_PATH/$1"
}

# Everything is read before anything runs: this script may come through the connection itself.
main "$@"
exit
