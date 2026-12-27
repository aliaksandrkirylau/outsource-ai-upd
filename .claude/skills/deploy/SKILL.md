---
name: deploy
description: How a task that touches the deploy of the connected project is done and checked without touching the server. The project's own deploy is followed; a project that has none and asks for one gets the template. Used by the coder and the checker of /task when a task names the deploy files.
user-invocable: false
---

# Deploy: changed by a task, started by the user

The flow never connects to a server and never deploys. How a new version reaches the users stands in the card (`kb/project.md`, `Deploy`) and in the map; every report of a task ends with that step for the user. A task that changes a deploy file (`deploy.sh`, a Dockerfile, a compose file, a CI workflow, a unit file, a proxy config) is `high`: a mistake there stops the running product.

## The project has a deploy

It is followed as it is: its script, its layout, its names. The task changes the lines it needs and nothing around them.

- Read first what the script does on the server, step by step, and write the steps into the task's section. What is not in the files (a webhook, a timer that pulls, steps the user does by hand) is `unknown` and a question for the report, never a guess built into the script.
- Never, unless the task says so in words: a step that deletes data or volumes, `docker system prune`, a restart of something that is not this project's, a change of the place where the product's own settings live on the server.
- A change that needs a new setting on the server, a new port, a migration or a new service is a step for the user in the report, in the order in which it must happen around the deploy.

## The proof here

All of it run, not read, each call with a limit (`CLAUDE.md` §Time). The deploy files are tried on this machine only: no step reaches the server.

- `bash -n` for every changed shell script, and `shellcheck` when it is there;
- a changed Dockerfile: the image is built, in the background, limit 300 seconds, and started the way the card's Running it here says, as far as the card's Live and test allows without asking;
- a changed compose file: `docker compose -f <file> config -q` (with `-q`: without it the command prints the values of the settings). A compose file that the card uses to run the product here is brought up as in any task; the production one is not, when its names and ports are those of the stack that already runs on this machine;
- a changed script: its paths with stand-ins for `ssh`, `scp`, `rsync` and `docker` first in `PATH` that write down their calls; in the list of calls nothing touches a thing that is not this project's;
- a changed CI workflow: read it against the documentation of the CI; it cannot be run here, and the report says so.

What only the real server can show stands in the report: "not checked on the server", with the first safe step for the user (a dry run or a check mode when the script has one).

## The project has no deploy and the task asks for one

`guide/deploy-template/` holds a finished deploy for one container behind nginx, with a SQLite file or no data: first deploy, update, a broken update that comes back with its data, rollback. It was run whole against a throwaway server, so it is filled in, not written again:

1. Copy its contents into `product/` (`cp -r guide/deploy-template/. product/`). `deploy.env` goes into the project's `.gitignore`, `*.sh text eol=lf` into its `.gitattributes`.
2. `deploy/project.sh`: every value. `HEALTH_PATH` has to exist in the product, answer without a sign-in and read the database.
3. `Dockerfile` and `.dockerignore`: for the stack. What must stay: a normal user with the number of `APP_UID`, `/data` owned by that user, everything lasting below `/data`, the program listening on `0.0.0.0:APP_INNER_PORT`.
4. `compose.prod.yml`: the settings that are the same on every server; the service name in both compose files.
5. `deploy.env.example`: `DEPLOY_PATH` and `DEPLOY_NAME` with the name of the product.
6. Not touched: `deploy/server.sh`, `deploy/backup.py`, the rest of `deploy.sh`.

The product needs more than the template has (a database server, several services with data, no Docker), or it already runs on the server in another way: the template is only a start, the rules below hold, and the move from the old way to the new one is a list of steps for the user, never a step of the script. A server that already runs something: the user starts `guide/server-info.sh` there and pastes the output; it only reads.

## Rules for a new `deploy.sh`

1. Bash, `set -euo pipefail`, LF line ends, a trap that says at which step it stopped.
2. Settings come from `deploy.env` (untracked, an example beside it). The product's own secrets are in a file on the server that the script never prints and never overwrites.
3. `./deploy.sh --check` changes nothing: settings complete, the local tree committed, tools on both sides, ssh works, disk space, the ports free or already ours.
4. It touches only what belongs to this project. A proxy file: keep the old one, test the configuration, then reload, never restart.
5. Data first: a dated backup of the database and the uploads before a migration.
6. The new version starts, then a health check with a time limit. It fails: the previous version comes back, exit code 1. `./deploy.sh --rollback` does the same by hand.
7. Safe to run twice; one lock, so that two runs do not mix. No secret in the output, no `set -x`.
