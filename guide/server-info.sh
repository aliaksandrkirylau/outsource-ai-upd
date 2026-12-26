#!/bin/sh
# Shows what already runs on a server, so that deploy.sh fits it. It only reads and changes nothing.
# On your machine:  ssh <user>@<host> 'sh -s' < guide/server-info.sh
# Paste the output at the checkpoint. It prints no environment variables and no file contents; look it over before you paste.
part() { printf '\n== %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }

part "system"
uname -srm
[ -r /etc/os-release ] && grep -E '^(PRETTY_NAME)=' /etc/os-release
echo "user: $(id -un), groups: $(id -Gn)"
if have sudo && sudo -n true 2>/dev/null; then echo "sudo: without a password"; else echo "sudo: asks for a password, or none"; fi

part "room"
df -h / 2>/dev/null
have free && free -h
have nproc && echo "processors: $(nproc)"

part "tools"
for tool in docker git node python3 nginx caddy apache2 traefik certbot psql mysql sqlite3 rsync curl systemctl ufw; do
  have "$tool" && echo "$tool: $(command -v "$tool")"
done
have docker && docker --version && docker compose version 2>/dev/null

part "ports in use"
if have ss; then ss -tln; elif have netstat; then netstat -tln; fi

part "containers and compose projects"
if have docker; then
  docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' 2>&1
  docker compose ls -a 2>/dev/null
  docker network ls 2>/dev/null
fi

part "services started by hand"
have systemctl && ls /etc/systemd/system/*.service 2>/dev/null

part "proxy: file names and domains"
ls /etc/nginx/sites-enabled /etc/nginx/conf.d /etc/caddy 2>/dev/null
grep -rhE '^[[:space:]]*(server_name|listen|proxy_pass)' /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | sort -u
[ -r /etc/caddy/Caddyfile ] && grep -E '^[^[:space:]#].*\{' /etc/caddy/Caddyfile

part "projects"
ls -d /opt/* /srv/* /var/www/* "$HOME"/*/ 2>/dev/null
exit 0
