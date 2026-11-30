# Example: guard and settings of a cloud and realtime media stack

What the project of this example added on top of the core guard and settings. The stack: AWS (containers, logs, a managed agent runtime), Terraform, a CI server that deploys, Gradle and Python repositories, and a realtime media vendor with its own CLI and MCP server. The developer had read access to the cloud accounts and never deployed from a session. Take the shapes, not the values: every name below is a stand-in.

## 1. `guard_config.json`: modules and cloud lists

```json
"modules": ["cloud", "shell_deep"],
"cloud": {
  "programs": {
    "aws": {
      "value_options": ["--profile", "--region", "--output", "--query"],
      "read": ["* describe-*", "* list-*", "* get-*", "* filter-log-events", "logs tail", "s3 ls", "sts get-caller-identity"],
      "never": ["* get-secret-value", "* get-login-password", "* get-authorization-token", "* assume-role*",
                "* get-parameter* --with-decryption", "configure export-credentials"]
    },
    "terraform": {"value_options": [], "read": ["version", "fmt", "validate", "init -backend=false"]},
    "media-cli": {
      "value_options": ["--project", "--url"],
      "read": ["* list", "* ls", "* get", "* describe", "* logs", "* status"],
      "never": ["token *", "* create-token"]
    }
  },
  "runners": ["make"],
  "deploy_targets": ["deploy*", "release*", "rollback*", "publish*", "push*", "*_login", "smoke_live*"],
  "deploy_scripts": ["deploy*", "rollback*", "update_*_service*", "post_deploy*", "capture_rollback*", "*retag*"],
  "refuse_env": ["ALLOW_PROD_*", "SKIP_CONFIRM", "PUSH_VERSION_TAG"]
}
```

| Choice | Why |
|---|---|
| `terraform plan` left off the read list | it needs state credentials and was run by the developer |
| `smoke_live*` and `post_deploy*` refused | these targets call the deployed system and place real calls with real cost |
| `refuse_env` | the Makefiles had override variables that skip a confirmation or allow a production target |
| `*_login` targets refused | a registry login writes a credential to the machine |
| No rule for the CI server | no session had its CLI; its deploy jobs start from its own web page, by hand |

## 2. The media vendor's MCP server

Its read tools used verbs outside the core list (count, diff, validate), so the server got its own entry:

```json
"connectors": {
  "claude_ai_*": [],
  "????????-????-????-????-????????????": [],
  "media_vendor": ["count", "diff", "validate", "get_invite"]
}
```

Every other tool of the server stays refused, including one that generated test scenarios from a recorded session at a cost: the developer ran it in the vendor console.

## 3. `settings.json` entries that went with it

| List | Entries (shape) | Note |
|---|---|---|
| ask | `Bash(media-cli *)`, `Bash(./gradlew *publish*)`, `Bash(docker compose push*)` | second layer for when the guard is off |
| deny | `Bash(*update_*_service*)`, `Bash(scripts/deploy*)`, `Bash(./scripts/deploy*)`, `Bash(bash scripts/deploy*)`, `Bash(make deploy*)`, `Bash(*ALLOW_PROD_*)` | each script in the spellings a session uses; the guard catches the rest |
| allow | `Bash(uv run pytest tests/unit*)`, `Bash(./gradlew test*)`, `Bash(./gradlew spotlessCheck*)` | saves prompts, but runs code an agent may have just written: decide per project |

## 4. Kept out after a trial

| Tried | Outcome |
|---|---|
| Allow rules for `gh pr comment` and push of task branches | removed: without the guard they run with no prompt at all |
| Reading the arguments of every program for command phrases | removed: it refused harmless commands such as a test filter that named a git command |
| Rules for browser automation built on the model's own description of a click | removed: a wrong description passed |
