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
| Own server with Docker | The template (§The template) |
| Own server without Docker | `deploy.sh` with a release folder per version and a systemd unit |
| A platform (Vercel, Fly, Railway and the like) | Its config file, and a `deploy.sh` around its official command line tool |
| Static pages | The build and the upload, by the target above |

The simplest one that fits the server as it is. What already runs there decides the ports, the proxy and the names, not the other way round.

## The template

`guide/deploy-template/` holds a finished deploy for one container behind nginx, with a SQLite file or no data. It was run whole against a throwaway server: first deploy, update, a broken update that destroyed the data and came back with it, rollback. So it is filled in, not written again:

1. Copy its contents into `product/` (`cp -r guide/deploy-template/. product/`). `deploy.env` goes into the product's `.gitignore`, `*.sh text eol=lf` into its `.gitattributes`.
2. `deploy/project.sh`: every value. `HEALTH_PATH` has to exist in the product, answer without a sign-in and read the database.
3. `Dockerfile` and `.dockerignore`: for the stack. What must stay: a normal user with the number of `APP_UID`, `/data` owned by that user, everything lasting below `/data`, the program listening on `0.0.0.0:APP_INNER_PORT`.
4. `compose.prod.yml`: `environment:` with the settings that are the same on every server (data folder, behind a proxy); the service name in both compose files. The settings of the user are the file `/app/.env` in the container: the product reads it itself, or compose gets `env_file:`.
5. `deploy.env.example`: `DEPLOY_PATH` and `DEPLOY_NAME` with the name of the product. nginx needs more than the printed file (WebSocket, large uploads): add it in `print_nginx` of `deploy.sh`.
6. Not touched: `deploy/server.sh`, `deploy/backup.py`, the rest of `deploy.sh`. Their messages stay in English; the steps for the user in `NEXT-STEPS.md` are in the user's language.

The proof here, 5 minutes, in two parts. Beside the waves, while the product is still stubs: `bash -n` for the three scripts; the image is built and started once with a volume, `/health` answers. At the end, when the files are brought up to date: the image is built again (the packages come from the cache), one record is made, the container is started again and the record is still there; `deploy/backup.py save` in that image gives a file. Every call with a limit (`CLAUDE.md` §Time). No throwaway server, no tests of the scripts: the template had them.

The product needs more than the template has (a database server, several services with data, no Docker): take the template as the start, follow the rules below, and §Check applies in full.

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

Only for scripts that are not the unchanged template. What can be proved here, all of it run, not read, in about 10 minutes:
- `bash -n deploy.sh`, and `shellcheck` when it is there;
- the production build is made and started locally, the health check answers, a restart keeps the data;
- own server: the script's paths with stand-ins for `ssh`, `scp`, `rsync` and `docker` first in `PATH` that write down their calls: `--check` with everything fine; a missing setting; a port in use; a first deploy; an update; a failed health check that rolls back; a second run at the same time. In the list of calls nothing touches a thing that is not ours;
- a platform: `--check` and the run with a stand-in for its tool: not signed in, a missing setting, a failed health check;
- own server, with Docker at hand: one real run inside a throwaway `docker:dind` container, with a stand-in for `ssh` that runs its last argument in bash. The whole script goes through `checks.py limit 240`, started in the background.

What only the real server can show is written into `NEXT-STEPS.md`: "not checked on the server", with `./deploy.sh --check` as the first step.
