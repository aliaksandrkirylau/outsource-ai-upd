---
name: deploy
description: How the deploy of a personal project is prepared and checked without touching the server. Rules for deploy.sh, its settings file, the server facts it rests on and the proof that it works. Used by the coder and the checker of /build when the plan names a deploy.
user-invocable: false
---

# Deploy: prepared by the run, started by the user

The run never connects to the server. It leaves `deploy.sh`, which the user starts. The facts it rests on are in `kb/plan.md` §Deploy: the target, the way in, what already runs there (the output of `guide/server-info.sh`), ports, domain, paths. A fact that is missing is a check in the script and a line in `NEXT-STEPS.md`, never a guess built into it.

## Which kind

| Target | What is made |
|---|---|
| Own server with Docker | `Dockerfile`, `compose.prod.yml`, `deploy.sh` (ssh, build or copy, `docker compose up -d`) |
| Own server without Docker | `deploy.sh` with a release folder per version and a systemd unit |
| A platform (Vercel, Fly, Railway and the like) | Its config file, and a `deploy.sh` around its official command line tool |
| Static pages | The build and the upload, by the target above |

The simplest one that fits the server as it is. What already runs there decides the ports, the proxy and the names, not the other way round.

## Rules for `deploy.sh` on an own server

1. Bash, `set -euo pipefail`, LF line ends (`.gitattributes` in the product), a trap that says at which step it stopped. Started from any folder.
2. Settings come from `deploy.env` (untracked, `deploy.env.example` beside it): host, user, port, path, domain. The product's own secrets are in an env file on the server that the script never prints and never overwrites; missing names are listed and it stops.
3. `./deploy.sh --check` changes nothing: settings complete, the local tree committed, tools on both sides with their versions, ssh works, disk space, the ports free or already ours, the proxy found, the domain points at the server. The normal run does the same first and stops at the first problem.
4. It touches only what belongs to this project: its own folder, its own compose project name, its own proxy file, its own service. Never `docker system prune`, never stop or restart what is not ours, never replace a shared config. A proxy file: keep the old one, test the configuration (`nginx -t` or `caddy validate`), then reload, never restart.
5. Data first: a dated backup of the database and the uploads before a migration; old backups beyond the last five are removed, only its own.
6. The new version starts, then a health check with a time limit. It fails: the previous version comes back, the logs of the failure are shown, exit code 1. `./deploy.sh --rollback` does the same by hand.
7. Safe to run twice. First deploy and update are the same command. One lock, so that two runs do not mix.
8. Every step prints one line. No secret in the output, no `set -x`.

Also: a health endpoint in the product; containers run as a normal user, with a restart rule, log rotation and only the port the proxy needs, bound to `127.0.0.1` behind a proxy.

## Rules for a platform

`deploy.sh` runs the official tool through the package runner (`npx <tool>@<version>`), never a global install. `--check`: the tool answers, the user is signed in, the project is linked, every needed setting exists there by name. The normal run: check, full checks of the product, deploy, health check of the new address; `--rollback` by the platform's own command where it has one. Limits that change the product (no lasting disk, time limits, no background process) are settled in the plan, not here. Nothing on the platform is created by the run: the first link of the project is a step for the user.

## Steps to do once

`NEXT-STEPS.md` lists them in order, each with the exact command and what it should print: the folder and its owner, the env file with the names to fill in, the DNS record, the certificate, the proxy file, the first `./deploy.sh --check`. Only what this server still needs by §Deploy.

## Check

What can be proved here, all of it run, not read:
- `bash -n deploy.sh`, and `shellcheck` when it is there;
- the production build is made and started locally, the health check answers, a restart keeps the data;
- own server: the script's paths with stand-ins for `ssh`, `scp`, `rsync` and `docker` first in `PATH` that write down their calls: `--check` with everything fine; a missing setting; a port in use; a first deploy; an update; a failed health check that rolls back; a second run at the same time. In the list of calls nothing touches a thing that is not ours;
- a platform: `--check` and the run with a stand-in for its tool: not signed in, a missing setting, a failed health check;
- own server, with Docker at hand: a real run against a throwaway container with sshd as the server.

What only the real server can show is written into `NEXT-STEPS.md`: "not checked on the server", with `./deploy.sh --check` as the first step.
