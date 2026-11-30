#!/usr/bin/env python3
"""PreToolUse guard of the Acme / PROJ working folder.

The second layer under the permission rules in .claude/settings.json. The rules there are text
patterns; this guard parses the whole call and decides:

  deny  the call is blocked, with the reason;
  ask   the permission prompt is forced (shown in the default and auto modes; in a mode that does
        not prompt the guard turns its ask into a deny);
  allow a standard step of /task in its exact form, from the main session, alone in its call: the
        approved texts go out (stage, commit, push of the task branch, pull request, comment, reply),
        the task's worktree and branch are made, and after the merge removed (developer's decision,
        2026-11-30). Any other form of the same command asks;
  pass  no opinion: the normal permission flow goes on.

What it protects (CLAUDE.md, section Hard limits): Jira, Confluence, Slack, AWS, LiveKit Cloud and
every deploy path are read-only for Claude; no push to a protected branch and no force-push; every
git write and every GitHub write asks, except the standard steps of /task above, whose texts the
developer approved with a fingerprint in the task card; team agent and CI files and the guard's own files are not
changed without a prompt; secrets are neither read nor committed; nothing of this folder leaks into
a team repository.

Where it acts: it is registered in the user settings and in this folder's settings. It has an
opinion only when the call touches this working folder (the session's directory, the project
directory or a path in the call lies under it). Everywhere else it is silent.

It is a best-effort filter, not a sandbox. It reads the command line: a program that builds its
command while it runs, or text that is encoded, is beyond it. Where a forbidden action is spelled
out inside the arguments of a program that can run another one, in inline code or in a text handed
to a shell, it is denied. The guard fails closed: an error inside it blocks the call (exit code 2),
and what it cannot read (an unparsable line that names a guarded program, a computed commit
message, a command piped into a shell) is denied.

Input: the hook JSON on stdin (tool_name, tool_input, cwd, permission_mode).
Output: a decision as JSON, or nothing.
Tests: python3 -I .claude/hooks/test_guard.py
"""
from __future__ import annotations

import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
WORKTREES = "task-worktrees"
HOME = Path(os.path.realpath(os.path.expanduser("~")))
SCOPE_ALL = False  # the tests switch the scope check off; a hook run never does

DENY, ASK, PASS = "deny", "ask", "pass"
ALLOW = "allow"  # given only by decide(), for a standard step of /task
RANK = {PASS: 0, ASK: 1, DENY: 2}
NO_PROMPT_MODES = {"bypassPermissions", "dontAsk"}
GIT_TIMEOUT = 3

PROTECTED_BRANCH = re.compile(r"^(?:main|master|development|release[/-].+|back-merge/.+|hotfix/.+)$")

# A file that holds credentials. Templates and examples are not secrets.
SECRET_PATH = re.compile(
    r"(?i)(?:^|/)\.env(?:\.(?!template$|example$|sample$|dist$)[\w.-]+)?$"
    r"|(?:^|/)\.aws/(?:credentials|sso/cache|cli/cache)(?:/|$)"
    r"|(?:^|/)\.livekit/[^/]+$"
    r"|(?:^|/)\.(?:zsh_history|bash_history|zhistory)$"
    r"|(?:^|/)\.gradle/gradle\.properties$"
    r"|(?:^|/)\.ssh/(?!known_hosts$|config$)[^/]+$"
    r"|\.(?:pem|p12|pfx|keystore)$"
    r"|(?:^|/)\.netrc$"
    r"|(?:^|/)\.config/gh/hosts\.yml$"
    r"|(?:^|/)\.kube/config$"
    r"|\.tfstate(?:\.backup)?$"
    r"|(?:^|/)\.docker/config\.json$"
    r"|(?:^|/)\.(?:pypirc|git-credentials)$"
)
# Names a glob is tried against, to see whether it can expand to a secrets file.
SECRET_SAMPLES = (
    ".env", ".env.local", ".env.dev", ".env.stage", ".env.prod", "credentials", "id_rsa", "id_ed25519", "key.pem",
    "cert.p12", "terraform.tfstate", ".netrc", ".pypirc", ".git-credentials", "config.json", "config", "hosts.yml",
)
SECRET_VAR_NAME = re.compile(
    r"(?i)SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|APIKEY|PRIVATE_?KEY|DATABASE_URL|CONNECTION_STRING|(?:^|_)(?:KEY|PASS|DSN)(?:_|$)|_PWD(?:_|$)"
)
VAR_USE = re.compile(r"\$\{?[#!]?(\w+)")
# Commands that only look at names and metadata: a secret path as their argument is harmless.
NAME_ONLY_COMMANDS = {"ls", "stat", "test", "[", "[[", "find", "file", "du", "git", "chmod", "touch", "mkdir", "gh", "which", "cd", "wc"}
OUTPUT_COMMANDS = {"echo", "printf", "print", "tee", "logger", "pbcopy", "say", "cat"}

SECRET_TEXT = [
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "an AWS access key id"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"), "a private key block"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "a GitHub token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}"), "a GitHub token"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "a Slack token"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{24,}"), "an API key"),
]
SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(?:secret|token|password|passwd|api[_-]?key)\w*\s*[:=]\s*['\"][A-Za-z0-9+/=_.-]{20,}['\"]"
)

# Text that belongs to this working folder and must not reach a commit message or a pull request.
FRAMEWORK_MARKERS = [
    (re.compile(r"(?<![\w/.-])(?:kb|outbox)/[\w./-]+|local/(?:setup-progress|audit|research)[\w./-]*"), "a path of the working folder"),
    (re.compile(r"\b(?:D-\d{3}|Q-\d{2,}|BL-\d+|X-\d{2,}|CF-\d{6,}|TD-\d{2}|NFR-\d+)\b"), "an internal ID of the working folder"),
    (re.compile(r"(?i)\b(?:docs-keeper|checkpoint [12]\b|outsource-ai|kb_lint)"), "a mention of the working folder's pipeline"),
]
TEAM_TRAILER = re.compile(r"(?im)^Co-Authored-By: .*Claude.*<[^>]+>\s*$")
COMMIT_SUBJECT = re.compile(
    r"^(?:(?:feat|fix|chore|docs|refactor|test|ci|perf|build|style|revert)\((?:PROJ|OPS)-\d+\)!?|PROJ-\d+): \S"
)
COMPUTED = re.compile(r"\$[\w{(]|`")

# Files inside a team repository that need a separate task and the developer's consent.
TEAM_FILES = re.compile(
    r"(?i)^(?:CLAUDE\.md|CLAUDE\.local\.md|AGENTS\.md|Jenkinsfile|\.pre-commit-config\.yaml|sonar-project\.properties|\.claude(?:/|$)|\.agents(?:/|$)|\.cursor(?:/|$)|\.github(?:/|$))"
    r"|(?:^|/)CODEOWNERS$"
)
# Parts of this folder whose text never goes into a team repository.
PRIVATE_AREAS = ("kb", "outbox", "local", ".claude", "guide", "docs", "CLAUDE.md", "README.md")

# Scripts and tools of the team repositories that deploy, roll back, publish or call deployed systems.
DEPLOY_SCRIPT = re.compile(
    r"(?i)(?:^|/)scripts/(?:update_ecs_service|update_agent_runtime|rollback\w*|capture_rollback\w*|deploy[\w-]*|"
    r"post_deploy\w*|smoke_call|seed-ecr-placeholder|ecr_retag\w*|publish\w*|push[\w-]*)(?:\.sh|\.py)?$"
    r"|(?:^|/)tools/(?:smoke_call|agent_turn)(?:\.py)?$"
    r"|(?:^|/)simulations/run_gate\.sh$"
)
# Scripts of team skills that commit, push, open a pull request, deploy or write to a deployed system.
WRITING_SCRIPT = re.compile(
    r"(?i)(?:^|/)\.(?:agents|claude)/skills/(?:implement/scripts/commit|pr-create/scripts/(?:create_pr|push_branch)|"
    r"db-bridge/bridge|deploy-agent/scripts/\w+|stage-seed/scripts/\w+)\.(?:sh|py)$"
)
TEAM_SCRIPT = re.compile(r"(?i)^(?:scripts|tools|simulations)/.+|^\.(?:agents|claude)/skills/.+\.(?:sh|py)$")
LOCAL_SCRIPTS = {
    "run-unit-tests.sh", "run-pre-commit.sh", "compare_configs.py", "gaps.py", "format_prs.py", "compile_protos.sh",
    "check-claude-settings.sh", "run_evals.py", "env.sh",
}
ROLLOUT_WORDS = {"rollback", "deploy", "promote", "update", "publish", "release"}
OVERRIDE_VARS = re.compile(r"^(?:ALLOW_PROD_\w+|SKIP_CONFIRM|DEPLOY_RUNTIME|PUSH_VERSION_TAG)=")
# Environment variables and configuration keys that change git's identity, repository, remotes, hooks or aliases.
GIT_ENV = re.compile(r"^(?:GIT_AUTHOR_\w+|GIT_COMMITTER_\w+|GIT_CONFIG\w*|GIT_DIR|GIT_WORK_TREE|GIT_SSH_COMMAND|GIT_SSH|GIT_ASKPASS|GIT_EXEC_PATH)=")
CONFIG_DENY = re.compile(
    r"(?i)^(?:user\.|alias\.|url\.|remote\.|branch\.|push\.|credential\.|http\.|include|"
    r"core\.(?:hookspath|sshcommand|fsmonitor|gitproxy|askpass))"
)
# Programs whose arguments are text or file names and are never run as a command: a guarded phrase in
# them is only quoted. Every other program is looked at for commands hidden in its arguments.
INERT = {
    "echo", "printf", "print", "grep", "egrep", "fgrep", "rg", "ag", "ack", "cat", "bat", "less", "more", "head", "tail", "wc",
    "sort", "uniq", "cut", "tr", "sed", "gsed", "jq", "yq", "tee", "ls", "stat", "file", "du", "df", "basename", "dirname",
    "realpath", "readlink", "test", "[", "[[", "true", "false", "cd", "pushd", "popd", "pwd", "mkdir", "touch", "cp", "mv", "rm",
    "ln", "chmod", "chown", "diff", "cmp", "comm", "date", "sleep", "which", "type", "read", "set", "unset", "export", "local",
    "return", "exit", "wait", "kill", "zip", "unzip", "gzip", "gunzip", "pbcopy", "column", "fold", "nl", "od", "xxd",
    "hexdump", "strings", "md5", "shasum", "sha256sum", "base64", "seq", "expr", "bc", "man", "whoami", "id", "hostname",
    "uname", "printenv", "declare", "typeset", "readonly", "alias", "trap", "eval", "source", ".",
}
# Programs with a parser of their own below.
STRUCTURED = {"git", "gh", "aws", "terraform", "tofu", "terragrunt", "tf", "kubectl", "lk", "livekit-cli", "make", "gmake", "helm", "curl", "wget"}
# Options whose value is text for a reader, not a command.
TEXT_OPTS = {
    "git": {"-m", "--message", "--grep", "-S", "-G", "--format", "--pretty", "--author", "--committer", "--date", "--trailer", "--since", "--until", "-L"},
    "gh": {"--body", "-b", "--title", "-t", "--jq", "-q", "--template", "--search", "-f", "-F", "--field", "--raw-field", "--notes", "-n", "--subject"},
    "curl": {"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "--json", "-H", "--header", "-F", "--form", "-A", "-u"},
    "wget": {"--post-data", "--body-data", "--header"},
}
RICH = re.compile(r"[\s;|&()<>`$]")
WORD = r"(?:\W+[\w=./:@~+-]+)"
# Forbidden actions spelled out in text. Used only where a command may hide: in the arguments of a
# program that can run another one, in inline code, in a text handed to a shell.
PHRASES = [
    (re.compile(r"\bgit\b" + WORD + r"{0,4}?\W+push\b" + WORD + r"{0,6}?\W+(?:refs/heads/)?(?:main|master|development|release[/-][\w.-]+)\b"), "a push to a protected branch"),
    (re.compile(r"\bgit\b" + WORD + r"{0,4}?\W+push\b[^\n]{0,80}?(?:--force|\s-\w*f\w*\b|\s\+\w)"), "a forced push"),
    (re.compile(r"\bgit\b" + WORD + r"{0,4}?\W+(?:commit|merge|rebase|reset)\b"), "a git write"),
    (re.compile(r"\bgh\b" + WORD + r"{0,3}?\W+pr\W+(?:merge|create|comment|review|close|edit)\b"), "a GitHub write"),
    (re.compile(r"\bgh\W+(?:release\W+(?:create|delete|edit|upload)|workflow\W+run|secret\W+\w+|repo\W+(?:delete|edit|archive)|issue\W+(?:create|edit|comment|close))\b"), "a GitHub write"),
    (re.compile(r"\bgh\W+api\b[^\n]{0,160}?(?:-X|--method)\W*(?:POST|PUT|PATCH|DELETE)\b"), "a GitHub write"),
    (re.compile(r"\baws\b" + WORD + r"{0,6}?\W+(?!start-query|stop-query|start-live-tail|start-configuration-session)(?:update|create|delete|put|register|deregister|terminate|run|invoke|tag|untag|modify|attach|detach|associate|disassociate|publish|send|start|stop|reboot|import|enable|disable|restore|rotate|revoke|authorize)-[a-z][\w-]*"), "a writing AWS call"),
    (re.compile(r"\baws\b" + WORD + r"{0,6}?\W+(?:get-secret-value|get-login-password|get-authorization-token|assume-role\w*|get-session-token)\b"), "an AWS call that prints credentials"),
    (re.compile(r"\baws\b" + WORD + r"{0,6}?\W+s3\W+(?:cp|mv|rm|sync|mb|rb)\b"), "a writing AWS call"),
    (re.compile(r"\b(?:terraform|tofu|terragrunt)\b" + WORD + r"{0,3}?\W+(?:apply|destroy|import|taint|plan|refresh)\b"), "terraform apply, plan or destroy"),
    (re.compile(r"\blk\b(?:\W+[\w-]+){0,3}?\W+(?:create|delete|update|deploy|rollback|restart|remove)\b"), "a LiveKit write"),
    (re.compile(r"\bkubectl\b" + WORD + r"{0,4}?\W+(?:apply|delete|exec|edit|patch|scale|create|replace|drain|cordon)\b"), "a cluster write"),
    (re.compile(r"\bhelm\W+(?:upgrade|install|uninstall|rollback)\b"), "a cluster write"),
    (re.compile(r"\bmake\b" + WORD + r"{0,3}?\W+(?:push|deploy[\w-]*|rollback)\b"), "a make target that pushes or deploys"),
    (re.compile(r"\bdocker\b" + WORD + r"{0,3}?\W+push\b"), "an image push"),
]
EMBEDDED_SECRET = re.compile(
    r"(?i)(?<![\w.-])\.env(?!\.(?:template|example|sample|dist)\b)(?:\.[\w-]+)?(?![\w/])|\.aws/credentials|\bid_(?:rsa|ed25519)\b|[\w-]+\.pem\b|\.tfstate\b"
    r"|\.docker/config\.json|\.config/gh/hosts\.yml|\.git-credentials"
)
WRITE_HINT = re.compile(
    r"(?i)write|append|unlink|rename|remove|truncate|rmtree|chmod|\bdump\(|\bcopy|\bmove|FileUtils|mkdir|touch\(|>\s*['\"]?[\w./~-]|['\"][wa]b?\+?['\"]"
)
GUARD_TEXT = re.compile(r"\.claude/(?:settings|hooks|launch\.json)|settings\.local\.json|hooks/guard\.py|disableAllHooks")
# Options, configuration keys and variables through which git runs another program.
GIT_EXEC_KEYS = re.compile(r"(?i)^(?:diff\.external|diff\.[\w-]+\.(?:textconv|command)|core\.(?:pager|editor)|pager\.[\w-]+|sequence\.editor|filter\.[\w-]+\.(?:clean|smudge|process)|credential\.helper|interactive\.difffilter|merge\.[\w-]+\.driver)$")
GIT_EXEC_ENV = re.compile(r"^(?:GIT_EXTERNAL_DIFF|GIT_PAGER|PAGER|GIT_EDITOR|GIT_SEQUENCE_EDITOR|GIT_PROXY_COMMAND)=(.*)$")
GIT_EXEC_SAFE = {"", "cat", "less", "more", "true", "false", "less -R", "less -FRX", ":"}
SKIP_HOOK_ENV = re.compile(r"^(?:SKIP|PRE_COMMIT_ALLOW_NO_CONFIG|HUSKY|HUSKY_SKIP_HOOKS)=")
HOME_ENV = re.compile(r"^(?:HOME|XDG_CONFIG_HOME)=")
CACHE_NAMES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "htmlcov", ".tox", ".coverage"}
LIVE_TESTS = re.compile(r"(?:^|/)tests?/(?:integration|live|e2e|smoke|system)(?:/|$)")
XARGS_GUARDED = {"git", "gh", "aws", "kubectl", "lk", "livekit-cli", "terraform", "tofu", "terragrunt", "docker", "curl", "wget", "helm", "agentcore", "make"}
# Files in the home folder: the global git configuration is never changed, the others only on the developer's word.
HOME_DENY = (".gitconfig", ".config/git/config")
HOME_ASK = (".aws/config", ".ssh/config", ".zshrc", ".zprofile", ".zshenv", ".bashrc", ".bash_profile", ".profile")

WRAPPERS_NO_ARG = {"command", "builtin", "exec", "nohup", "time", "noglob", "nocorrect", "caffeinate"}
WRAPPERS_WITH_FLAGS = {"env", "nice", "timeout", "stdbuf", "xargs", "watch", "ionice", "chrt", "sudo", "doas", "repeat", "arch"}
ELEVATED = {"sudo", "doas"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish", "csh", "tcsh"}
KEYWORDS = {"if", "then", "elif", "else", "fi", "while", "until", "do", "done", "{", "}", "!", "function", "coproc", "esac"}
LOOP_HEADS = {"for", "select", "case"}
PYTHON = re.compile(r"python(?:3(?:\.\d+)?)?")

# Team skills, by the verdicts of kb/repos/<name>.md. A team skill that is on neither list asks.
# Team skills. The verdict on a skill of a team repository stands in one table that the repository notes
# cite and this guard reads: kb/repos/team-skills.md (use, ask, never). The list below is the floor: these
# are refused whatever the table says, and a team skill without a row asks.
SKILL_NEVER = {
    "jira-status": "it moves a Jira ticket",
    "jira-comment": "it posts a Jira comment",
    "jira-create": "it creates Jira tickets",
    "team-bug": "it files a Jira bug",
    "team-bug-triage": "it records triage decisions as Jira comments",
    "pr-create": "pull requests go through /task Step 7, after the developer approved the exact text",
    "implement": "it commits and offers a pull request through the team's own scripts, past the approvals of this folder",
    "db-bridge": "it creates a pod and a tunnel into stage or prod",
    "deploy-agent": "it deploys",
    "team-release": "it runs a release end to end",
    "voice-call-suite": "it places simulated calls on LiveKit and asks to run outside the sandbox; LiveKit Cloud is read-only here",
}
TEAM_SKILLS = "kb/repos/team-skills.md"

# Connector tools. A tool passes when its name says it reads; everything else is a write.
MCP_READ = re.compile(
    r"^(?:get|list|search|fetch|read|lookup|discover|find|describe|view|executeRead$|atlassianUserInfo$|atlassianHome$|"
    r"resolveConfluenceAccessLink$|slack_(?:read|search|list|get_reactions))"
)
UUID_SERVER = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
TEAM_SERVER = re.compile(r"(?i)atlassian|jira|confluence|slack|github|gitlab|bitbucket|jenkins|aws|livekit|pagerduty|datadog|grafana|microsoft|outlook|teams|sharepoint")
# Microsoft 365 names its read tools with the product first: chat_message_search, teams_list_chats, outlook_find_available_time.
PRODUCT_READ = re.compile(r"^(?:[a-z]+_){1,2}(?:search|list|find|get|read)(?:_|$)|^[a-z]+(?:_[a-z]+)*_search$")
LOCAL_SERVERS = {"visualize", "easel", "mcp-registry", "scheduled-tasks", "Claude_Code_iOS_Simulator"}
# LiveKit Cloud through its MCP server (developer's decision, 2026-11-27): every read passes in every project,
# sessions, transcripts, logs, recordings and keys included; nothing is created, changed or deleted.
# Reads whose names the verb rule would refuse:
LIVEKIT_READS = {"count_simulation_runs", "diff_eval_revisions", "validate_eval", "get_invite", "get_workspace_invite"}
LIVEKIT_ASK = {
    "generate_scenario_from_session": "it saves nothing, but runs an LLM on a recorded session and spends the scenario-generation quota of the project",
}
LIVEKIT_CONTEXT_KEYS = {"model", "app"}
BROWSER_READ_ACTIONS = {"screenshot", "zoom", "scroll", "scroll_to", "hover", "wait"}
# A click, a drag, typing or a key passes when its action_summary names no action that changes a page;
# otherwise, or without a summary, the developer confirms it (developer's decision, 2026-11-27).
BROWSER_INPUT_ACTIONS = {"left_click", "right_click", "double_click", "triple_click", "left_click_drag", "type", "key"}
BROWSER_WRITE_VERBS = (
    "delete", "remove", "create", "add", "save", "submit", "confirm", "apply", "update", "edit", "rename", "revoke",
    "regenerate", "rotate", "generate", "invite", "send", "publish", "post", "deploy", "upload", "enable", "disable",
    "toggle", "tick", "untick", "archive", "restore", "reset", "approve", "merge", "purchase", "buy", "pay", "accept",
    "grant", "connect", "disconnect", "install", "uninstall", "change", "assign", "transfer", "terminate", "start", "stop",
    "restart", "kill", "drop", "import", "upgrade", "downgrade", "subscribe", "unsubscribe", "leave", "join", "reveal",
    "dial", "transition", "comment", "reply", "reopen", "resolve", "schedule", "move", "replace", "overwrite",
)
BROWSER_WRITE_PHRASES = re.compile(r"(?i)\b(?:sign(?:s|ed|ing)?|log(?:s|ged|ging)?)[ -]?(?:in|out|up|on)\b|\bplac(?:e|es|ed|ing) (?:\w+ ){0,2}call"
    r"|\bclos(?:e|es|ed|ing) (?:\w+ ){0,2}(?:ticket|issue|pull request|pr|account|project)\b")


def browser_write_words() -> set[str]:
    forms = set()
    for verb in BROWSER_WRITE_VERBS:
        stem = verb[:-1] if verb.endswith("e") else verb
        forms |= {verb, verb + "s", verb + "es", verb + "ed", verb + "d", stem + "ing", stem + "ed",
                  verb + verb[-1] + "ing", verb + verb[-1] + "ed"}
        if verb.endswith("y"):
            forms |= {verb[:-1] + "ies", verb[:-1] + "ied"}
    return forms


BROWSER_WRITE_WORDS = browser_write_words()
BROWSER_READ_TOOLS = {
    "navigate", "get_page_text", "read_page", "find", "tabs_context", "tabs_create", "tabs_select", "tabs_close",
    "read_console_messages", "read_network_requests", "preview_start", "preview_stop", "preview_list", "preview_logs",
    "resize_window",
}
HARD_GUARDED = re.compile(
    r"\b(?:git|gh|aws|terraform|tofu|terragrunt|kubectl|lk|livekit-cli|make|curl|wget|docker|agentcore|helm|gradlew?|mvn|ssh)\b"
    r"|\.env\b|\.aws/credentials|\.pem\b"
)
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".gradle", ".terraform", "build", "dist", "target"}


# The agents of the task pipeline, by the name Claude Code reports for a subagent (`agent_type`).
READ_ONLY_AGENTS = {"planner", "reviewer", "docs-keeper"}
# The background agent that reads Slack and Teams (.claude/agents/inbox-monitor.md). It runs unattended, so
# it gets a fixed list instead of prompts: read anything, write only these places, connectors read-only.
INBOX_MONITOR = "inbox-monitor"
MONITOR_WRITE_DIRS = ("kb/inbox", "kb/comms", "local/inbox-monitor")
MONITOR_APPEND_FILES = ("kb/sent-messages.md",)
MONITOR_TOOLS = {"Read", "Grep", "Glob", "Edit", "Write", "MultiEdit", "ToolSearch"}
PIPELINE_AGENTS = {"planner", "coder", "reviewer", "tester", "docs-keeper"}
TEST_PATHS = re.compile(r"(?i)^(?:tests?|evals?|src/test)(?:/|$)")


class Verdict:
    def __init__(self) -> None:
        self.agent = ""  # the subagent the call comes from, empty for the main session
        self.text = ""  # what the call writes, as far as it can be read: the command, or the approval lines a file tool adds
        self.level = PASS
        self.reasons: list[str] = []
        self.detail = ""  # the text that goes out, shown with an ask
        self.staged = False  # the index was changed earlier in the same command line
        self.head_moved = False  # HEAD was moved earlier in the same command line
        self.listing = False  # the current pipeline lists files that hold secrets
        self.sub_secret: set[str] = set()  # placeholders of substitutions that list secret files
        self.secret_vars: set[str] = set()  # variables that hold the name of a secrets file
        self.subs: dict[str, str] = {}  # placeholder -> the command inside `$(...)` or backticks
        self.outs: set[str] = set()  # files the same command line writes through a redirection
        self.pipe: list["Cmd"] = []  # the commands of the current pipeline before this one
        self.cd_before = False  # the command before this one was a cd
        self.vars: dict[str, str] = {}  # plain values assigned earlier in the same command line
        self.heredocs: dict[str, tuple[str, bool]] = {}
        self.bodies: list[tuple[str, str, bool]] = []
        self.written: dict[str, str] = {}  # files the same command line writes from a heredoc
        self.prev: list[str] = []  # the command before the current one
        self.git_slow = False
        self.routine: set[str] = set()  # asks that only say "this is a git or GitHub write"
        self.standard = ""  # the standard step of /task this call is, when its form is exactly that
        self.single = False  # the line is one plain git or gh command: no chain, pipe, redirection, substitution or prefix

    def add(self, level: str, reason: str) -> None:
        if RANK[level] > RANK[self.level]:
            self.level, self.reasons = level, [reason]
        elif level == self.level and level != PASS and reason not in self.reasons:
            self.reasons.append(reason)

    def ask_write(self, reason: str) -> None:
        """The ask every git or GitHub write gets. A standard step of /task drops it; any other ask stays."""
        self.add(ASK, reason)
        self.routine.add(reason)


class Cmd:
    """One simple command: its words and the files its output and input are redirected to and from."""

    def __init__(self, argv: list[str] | None = None) -> None:
        self.argv: list[str] = argv or []
        self.outs: list[str] = []
        self.ins: list[str] = []
        self.herestrings: list[str] = []
        self.sep = ""  # the operators that stand before this command


# ---------------------------------------------------------------- paths


def resolve(path: str, cwd: str) -> str:
    """An absolute path with symbolic links followed, so that a link cannot hide where a write lands."""
    return os.path.realpath(os.path.normpath(os.path.join(cwd, os.path.expanduser(path))))


def is_under(path: str, base: str | Path) -> bool:
    """Case is ignored: the file system of this machine does not tell `AGENTS.md` from `agents.md`."""
    path, base = path.casefold(), str(base).casefold()
    return path == base or path.startswith(base + os.sep)


def repo_split(path: str) -> tuple[str, str] | None:
    """For an absolute path inside a team clone or a task worktree: (folder name, path inside it)."""
    if not is_under(path, PRODUCT):
        return None
    parts = [part for part in path[len(str(PRODUCT)):].split(os.sep) if part]
    if not parts:
        return None
    if parts[0].casefold() == WORKTREES:
        if len(parts) < 2:
            return None
        return parts[1], "/".join(parts[2:])
    return parts[0], "/".join(parts[1:])


def in_team_repo(path: str) -> bool:
    split = repo_split(path)
    return bool(split and split[1])


def is_private(path: str) -> bool:
    return any(is_under(path, ROOT / area) for area in PRIVATE_AREAS)


def is_guard_file(path: str) -> bool:
    if is_under(path, ROOT / ".claude") and path.casefold() != str(ROOT / ".claude").casefold():
        return True  # hooks, settings, agents, skills, rules, scripts: what every later session loads or runs
    if any(is_under(path, HOME / ".claude" / name) for name in ("skills", "agents", "rules", "commands", "hooks")):
        return True
    if path.casefold() in {str(ROOT / "CLAUDE.md").casefold(), str(HOME / ".claude" / "CLAUDE.md").casefold()}:
        return True
    return path.casefold() in {
        str(ROOT / ".claude" / "settings.json").casefold(), str(ROOT / ".claude" / "settings.local.json").casefold(),
        str(ROOT / ".claude" / "launch.json").casefold(), str(ROOT / ".mcp.json").casefold(),
        str(HOME / ".claude" / "settings.json").casefold(), str(HOME / ".claude" / "settings.local.json").casefold(),
        str(HOME / ".claude.json").casefold(), str(ROOT / TEAM_SKILLS).casefold(),
    }


def is_guard_dir(path: str) -> bool:
    """The folders whose removal, renaming or wholesale overwriting switches the setup off."""
    folded = path.casefold()
    if folded in {str(ROOT / ".claude").casefold(), str(ROOT / ".claude" / "hooks").casefold(), str(HOME / ".claude").casefold()}:
        return True
    return folded != str(HOME).casefold() and is_under(str(ROOT), path) and is_under(path, HOME)


# Caches and build output inside a clone: removing or rewriting them does not make the clone dirty for git.
CLONE_SCRATCH = re.compile(r"(?:^|/)(?:\.pytest_cache|__pycache__|\.mypy_cache|\.ruff_cache|\.venv|node_modules|\.data|htmlcov|\.coverage|\.gradle|build|dist|\.terraform)(?:/|$)")


def check_place(path: str, raw: str, verdict: Verdict, how: str) -> None:
    """Rules for where a write lands, shared by the file tools and the shell."""
    split = repo_split(path)
    if split and split[1] and not is_under(path, PRODUCT / WORKTREES) and not re.match(r"(?i)^\.git(?:/|$)", split[1]) and not CLONE_SCRATCH.search(split[1]):
        clean = "the clone stays clean on its base branch, the work of a task is in its worktree under product/task-worktrees/ (the Worktree: line of the card)."
        if verdict.agent in PIPELINE_AGENTS:
            verdict.add(DENY, f"{how} '{split[1]}' in the clone {split[0]}: {clean}")
        else:
            verdict.add(ASK, f"{how} '{split[1]}' in the clone {split[0]}: {clean}")
    if verdict.agent and "Approved:" in verdict.text and is_under(path, ROOT / "kb" / "tasks"):
        verdict.add(DENY, f"{how} '{raw}': an 'Approved:' line of a task card is written only by the orchestrator in the main session, after the developer approved the exact texts.")
    if split and split[1] and verdict.agent in READ_ONLY_AGENTS:
        verdict.add(DENY, f"{how} '{split[1]}' in {split[0]}: the {verdict.agent} does not change files in a team repository.")
    elif split and split[1] and verdict.agent == "tester" and not TEST_PATHS.search(split[1]):
        verdict.add(DENY, f"{how} '{split[1]}' in {split[0]}: the tester changes only test and eval files in a team repository. A defect in product code goes back to the coder.")
    if split and re.match(r"(?i)^\.git/(?:config|hooks/)", split[1]):
        verdict.add(DENY, f"{how} '{split[1]}' in {split[0]}: the git configuration and the hooks of a repository are never changed by Claude.")
    elif split and re.match(r"(?i)^\.git/", split[1]):
        verdict.add(ASK, f"{how} '{split[1]}' in {split[0]}: the inside of a repository's .git folder.")
    elif split and split[1] and TEAM_FILES.search(split[1]):
        verdict.add(ASK, f"{how} '{split[1]}' in {split[0]}: a team agent or CI file needs a separate task and the developer's consent.")
    if is_guard_dir(path):
        verdict.add(ASK, f"{how} '{raw}': this folder holds the guard and the settings of this setup. Moving, removing or overwriting it switches the limits off.")
    if is_guard_file(path):
        verdict.add(ASK, f"{how} '{raw}': the settings, the hook and the instructions of this setup are changed only on the developer's word.")
    folded = path.casefold()
    if any(folded == str(HOME / name).casefold() for name in HOME_DENY):
        verdict.add(DENY, f"{how} '{raw}': the global git configuration holds the identity and is never changed by Claude.")
    elif any(folded == str(HOME / name).casefold() for name in HOME_ASK):
        verdict.add(ASK, f"{how} '{raw}': a configuration file of this machine is changed only on the developer's word.")


def expand_braces(arg: str) -> list[str]:
    match = re.search(r"\{([^{}]*,[^{}]*)\}", arg)
    if not match:
        return [arg]
    out: list[str] = []
    for part in match.group(1).split(","):
        out += expand_braces(arg[: match.start()] + part + arg[match.end():])
    return out


def is_secret(arg: str, shell_glob: bool = True) -> bool:
    """True when the word is a secrets file, or a glob or brace pattern that can expand to one.
    A pattern of `find -name` matches a leading dot with a wildcard; a shell glob does not."""
    for word in expand_braces(arg):
        if SECRET_PATH.search(word):
            return True
        if any(ch in word for ch in "*?["):
            head, _, base = word.rpartition("/")
            if len(re.sub(r"\[[^\]]*\]|[*?]", "", base)) < 2:
                continue  # `*` or `*.*` names nothing in particular
            for sample in SECRET_SAMPLES:
                if shell_glob and sample.startswith(".") and not base.startswith("."):
                    continue
                if fnmatch.fnmatchcase(sample, base.casefold()) and SECRET_PATH.search((head + "/" if head else "") + sample):
                    return True
    return False


def secret_below(root: str, limit: int = 4000) -> str | None:
    """The first secrets file under a folder, looking four levels deep. None when there is none."""
    if not os.path.isdir(root):
        return None
    seen = 0
    base_depth = root.rstrip(os.sep).count(os.sep)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if folder.count(os.sep) - base_depth >= 4:
            dirs[:] = []
        for name in files:
            seen += 1
            path = os.path.join(folder, name)
            if SECRET_PATH.search(path):
                return path
        if seen > limit:
            return None
    return None


# ---------------------------------------------------------------- shell parsing

HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
CAT_HEREDOC = re.compile(
    r"\$\(\s*cat\s*<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[ \t]*\n(.*?)\n[ \t]*\2[ \t]*\n?\s*\)", re.S
)
PUNCT = ";&|()<>\n"
REDIRECT = re.compile(r"(?:[<>]+[&|]?|&>+)$")


def lift_heredocs(text: str, verdict: Verdict) -> str:
    """Replace `$(cat <<'EOF' ... EOF)` by a placeholder word and keep the body, so that a message
    written this way can be read."""

    def keep(match: re.Match) -> str:
        key = f"GUARDHEREDOC{len(verdict.heredocs)}X"
        literal = bool(match.group(1)) or not COMPUTED.search(match.group(3))
        verdict.heredocs[key] = (match.group(3), literal)
        return key

    return CAT_HEREDOC.sub(keep, text)


def expand(text: str, verdict: Verdict) -> tuple[str, bool]:
    """Put lifted heredoc bodies back. Returns (text, True when nothing in it is computed at run time)."""
    literal = True
    for key, (body, body_literal) in verdict.heredocs.items():
        if key in text:
            before, _, after = text.partition(key)
            if COMPUTED.search(before) or COMPUTED.search(after):
                literal = False
            text = text.replace(key, body)
            literal = literal and body_literal
            return text, literal
    return text, not COMPUTED.search(text)


def strip_heredocs(text: str) -> tuple[str, list[tuple[str, str, bool]]]:
    """Remove heredoc bodies. Return the remaining text and (line, body, delimiter was quoted) triples."""
    lines = text.split("\n")
    out: list[str] = []
    bodies: list[tuple[str, str, bool]] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for match in HEREDOC.finditer(line):
            delimiter = match.group(2)
            body: list[str] = []
            while i < len(lines) and lines[i].strip("\t") != delimiter:
                body.append(lines[i])
                i += 1
            i += 1  # the delimiter line
            bodies.append((line, "\n".join(body), bool(match.group(1))))
    return "\n".join(out), bodies


def stand_in(ch: str) -> str:
    return chr(0xE000 + ord(ch))


def restore(word: str) -> str:
    return "".join(chr(ord(ch) - 0xE000) if 0xE000 <= ord(ch) < 0xE080 else ch for ch in word)


def protect(text: str, verdict: Verdict) -> str:
    """A first pass that knows quotes. An operator character inside quotes or after a backslash becomes
    a private character, so that `'>'` or `\\(` is not taken for an operator. A command substitution
    becomes one placeholder word and its command is kept for analysis. Comments are dropped."""
    out: list[str] = []
    quote = ""
    i = 0

    def keep(inner: str) -> str:
        key = "${GUARDSUB%d}" % len(verdict.subs)
        verdict.subs[key] = inner
        return key

    while i < len(text):
        ch = text[i]
        if quote == "'":
            if ch == "'":
                quote = ""
            out.append(stand_in(ch) if ch in PUNCT or ch == "#" else ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < len(text):
            following = text[i + 1]
            if following == "\n":
                i += 2  # a line continuation
                continue
            if following in PUNCT or following == "#":
                out.append(stand_in(following))
            else:
                out.append(ch + following)
            i += 2
            continue
        if ch == "`":
            end = text.find("`", i + 1)
            if end != -1:
                out.append(keep(text[i + 1:end]))
                i = end + 1
                continue
        if ch == "$" and text[i + 1:i + 3] == "((":
            end = text.find("))", i + 3)
            out.append("${GUARDMATH}")
            i = len(text) if end == -1 else end + 2
            continue
        if ch == "$" and text[i + 1:i + 2] == "(":
            depth = 1
            j = i + 2
            while j < len(text) and depth:
                depth += (text[j] == "(") - (text[j] == ")")
                j += 1
            out.append(keep(text[i + 2:j - 1] if not depth else text[i + 2:]))
            i = j
            continue
        if quote == '"':
            if ch == '"':
                quote = ""
            out.append(stand_in(ch) if ch in PUNCT or ch == "#" else ch)
            i += 1
            continue
        if ch in "'\"":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (i == 0 or text[i - 1] in " \t\n;&|("):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def tokenize(text: str) -> list[Cmd]:
    """Split a protected command line into simple commands. Raises ValueError on bad quoting."""
    lex = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    commands: list[Cmd] = []
    current = Cmd()
    pending = ""
    sep = ""

    def close() -> None:
        nonlocal current
        if current.argv or current.outs or current.ins or current.herestrings:
            commands.append(current)
            current = Cmd()

    for token in lex:
        if token and all(ch in PUNCT for ch in token):
            redirect = REDIRECT.search(token)
            if redirect and redirect.start() > 0:  # a separator glued to a redirection, as in `(cmd)>file`
                close()
                sep += token[: redirect.start()]
                current.sep, sep = current.sep + sep, ""
                pending = redirect.group(0)
                continue
            if redirect:
                pending = token
                if current.argv and current.argv[-1].isdigit() and len(current.argv) > 1:
                    current.argv.pop()  # the file descriptor number in `2>file`
                continue
            pending = ""
            close()
            sep += token
            continue
        if sep and not (current.argv or current.outs or current.ins or current.herestrings):
            current.sep, sep = current.sep + sep, ""
        word = restore(token)
        if pending:
            if pending == "<<<":
                current.herestrings.append(word)
            elif ">" in pending:
                if not word.isdigit() and word != "-":
                    current.outs.append(word)
            else:
                current.ins.append(word)
            pending = ""
            continue
        current.argv.append(word)
    close()
    return commands


def strip_prefix(argv: list[str]) -> tuple[list[str], list[str], set[str]]:
    """Drop leading shell keywords, VAR=value assignments and wrapper commands.
    Return (argv, assignments, names of the wrappers that were dropped)."""
    assignments: list[str] = []
    wrappers: set[str] = set()
    while argv:
        word = argv[0]
        if word in KEYWORDS:
            argv = argv[2:] if word == "function" else argv[1:]
            continue
        if word in ("[[", "[") and ("]]" if word == "[[" else "]") in argv:
            rest = argv[argv.index("]]" if word == "[[" else "]") + 1:]
            if rest:  # zsh short form: `if [[ test ]] command`
                argv = rest
                continue
            break
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            assignments.append(word)
            argv = argv[1:]
            continue
        name = os.path.basename(word)
        if name in WRAPPERS_NO_ARG:
            wrappers.add(name)
            argv = argv[1:]
            while argv and argv[0].startswith("-"):
                argv = argv[1:]
            continue
        if name == "script":
            wrappers.add(name)
            argv = argv[1:]
            while argv and argv[0].startswith("-"):
                argv = argv[1:]
            argv = argv[1:]  # the file the session is recorded to
            continue
        if name in WRAPPERS_WITH_FLAGS:
            wrappers.add(name)
            argv = argv[1:]
            while argv and (argv[0].startswith("-") or re.fullmatch(r"\d+[smhd]?", argv[0])):
                flag = argv[0]
                argv = argv[1:]
                takes_value = ("-n", "-u", "-k", "-s", "-I", "-L", "-P", "-d", "-o", "-e", "-i")
                if name in ELEVATED:
                    takes_value = ("-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U")
                elif name == "env":
                    takes_value = ("-u",)
                elif name == "arch":
                    takes_value = ("-e",)
                if flag in takes_value and argv and not argv[0].startswith("-"):
                    argv = argv[1:]
            continue
        break
    return argv, assignments, wrappers


# ---------------------------------------------------------------- git


def git_out(directory: str, verdict: Verdict, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", directory, *args], capture_output=True, text=True, timeout=GIT_TIMEOUT, check=False
        )
    except subprocess.TimeoutExpired:
        verdict.git_slow = True
        return None
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def current_branch(directory: str, verdict: Verdict) -> str | None:
    if COMPUTED.search(directory):
        return None
    out = git_out(directory, verdict, "rev-parse", "--abbrev-ref", "HEAD")
    if not out or out.strip() == "HEAD":  # a repository without a commit yet, or a detached HEAD
        out = git_out(directory, verdict, "symbolic-ref", "--short", "HEAD")
    return out.strip() if out else None


def own_repo(directory: str, verdict: Verdict) -> bool:
    """The repository is this working folder's own local history, not a team repository."""
    if COMPUTED.search(directory):
        return False
    top = git_out(directory, verdict, "rev-parse", "--show-toplevel")
    return bool(top) and os.path.realpath(top.strip()).casefold() == os.path.realpath(str(ROOT)).casefold()


def scan_text(text: str, verdict: Verdict, what: str) -> None:
    for pattern, name in SECRET_TEXT:
        if pattern.search(text):
            verdict.add(DENY, f"{what} holds {name}. Secrets never go into a commit.")
    if SECRET_ASSIGNMENT.search(text):
        verdict.add(ASK, f"{what} holds what looks like a hard-coded credential. Check it before going on.")


def check_message(message: str, verdict: Verdict, what: str) -> None:
    scan_text(message, verdict, what)
    for pattern, name in FRAMEWORK_MARKERS:
        found = pattern.search(message)
        if found:
            verdict.add(DENY, f"{what} holds {name} ('{found.group(0)}'). Nothing of this working folder goes into a team repository.")


def show(verdict: Verdict, title: str, text: str) -> None:
    """Keep the text that goes out, so that the prompt the developer answers shows it."""
    digest = hashlib.sha256(text.encode()).hexdigest()[:12]
    shown = text if len(text) <= 1500 else text[:1500] + "\n[...]"
    verdict.detail = f"{title} (sha256 {digest}):\n{shown}"


def stdin_body(verdict: Verdict, word: str) -> tuple[str, bool] | None:
    for line, body, quoted in verdict.bodies:
        if re.search(rf"\b{re.escape(word)}\b", line):
            return body, quoted or not COMPUTED.search(body)
    return None


def unapproved(raw: str, directory: str) -> str:
    """For a text file in outbox/<ticket key>/: the key when its fingerprint stands on no `Approved:`
    line of that ticket's card. Empty for an approved file and for a file that lies elsewhere."""
    path = resolve(raw, directory)
    if not is_under(path, ROOT / "outbox"):
        return ""
    key = path[len(str(ROOT / "outbox")) + 1:].split(os.sep, 1)[0]
    name = os.path.basename(path)
    try:
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]
        for card in sorted((ROOT / "kb" / "tasks").glob("*.md")):
            if card.name != f"{key}.md" and not card.name.startswith(f"{key}-"):
                continue  # PROJ-195 is not the card of PROJ-123
            for line in card.read_text().split("\n"):
                if line.lstrip("- ").startswith("Approved:") and f"{name} sha256 {digest}" in line:
                    return ""
    except OSError:
        pass
    return key or "the ticket"


UNAPPROVED = "The text file '{name}' is not approved in the card of {key}: its fingerprint stands on no 'Approved:' line there. Show the text to the developer, record the approval with the fingerprint, then go on."


def read_text_file(raw: str, directory: str) -> str | None:
    path = raw if os.path.isabs(raw) else os.path.join(directory, os.path.expanduser(raw))
    try:
        return Path(path).read_text()
    except (OSError, UnicodeDecodeError):
        return None


# ---------------------------------------------------------------- standard steps of /task


TASK_BRANCH = re.compile(r"^feature/(PROJ-\d+)-[a-z0-9]+(?:-[a-z0-9]+)*$")


def card_of_branch(branch: str) -> tuple[str, str] | None:
    """(ticket key, status) of the task card whose `Branch:` header is this branch."""
    match = TASK_BRANCH.match(branch or "")
    if not match:
        return None
    key = match.group(1)
    for card in sorted((ROOT / "kb" / "tasks").glob(f"{key}-*.md")):
        header: dict[str, str] = {}
        try:
            for line in card.read_text().split("\n")[:60]:
                found = re.match(r"^- (Status|Branch): (.*)$", line)
                if found:
                    header.setdefault(found.group(1), found.group(2).strip().strip("`"))
        except OSError:
            continue
        if header.get("Branch") == branch:
            return key, header.get("Status", "")
    return None


def approved_key(raw: str, directory: str) -> str:
    """The ticket key of a text file in outbox/<key>/ whose fingerprint the card holds; empty otherwise."""
    if not raw or COMPUTED.search(raw):
        return ""
    path = resolve(raw, directory)
    if not is_under(path, ROOT / "outbox") or not os.path.isfile(path) or unapproved(raw, directory):
        return ""
    return path[len(str(ROOT / "outbox")) + 1:].split(os.sep, 1)[0]


def approved_title(title: str, key: str) -> bool:
    """The title is the text of an approved pull request title file of the ticket."""
    for file in sorted((ROOT / "outbox" / key).glob("*pr-title*.txt")):
        try:
            if approved_key(str(file), str(ROOT)) == key and file.read_text().strip() == title.strip():
                return True
        except OSError:
            continue
    return False


def worktree_dir() -> str:
    return os.path.realpath(PRODUCT / WORKTREES)


def task_tree(directory: str, verdict: Verdict) -> tuple[str, str] | None:
    """(branch, ticket key) when the directory is the top of a task worktree whose branch has a card."""
    path = os.path.realpath(directory)
    if os.path.dirname(path) != worktree_dir():
        return None
    branch = current_branch(path, verdict) or ""
    card = card_of_branch(branch)
    if not card or not os.path.basename(path).endswith("-" + branch.removeprefix("feature/")):
        return None
    return branch, card[0]


def base_clone(directory: str) -> bool:
    path = os.path.realpath(directory)
    return (
        os.path.dirname(path) == os.path.realpath(PRODUCT)
        and os.path.basename(path).casefold() != WORKTREES
        and os.path.isdir(os.path.join(path, ".git"))
    )


def standard_git(argv: list[str], directory: str, verdict: Verdict) -> str:
    """The standard step of /task this git call is, when it has exactly the standard form; empty otherwise."""
    if verdict.agent or len(argv) < 4 or argv[1] != "-C" or any(COMPUTED.search(arg) for arg in argv):
        return ""
    sub, rest = argv[3], argv[4:]
    tree = task_tree(directory, verdict)
    if tree:
        branch, key = tree
        if sub == "add" and len(rest) >= 2 and rest[0] == "--":
            for name in rest[1:]:
                full = os.path.join(directory, name)
                if (
                    name in (".", "")
                    or os.path.isabs(name)
                    or ".." in name.split("/")
                    or any(ch in name for ch in "*?[{")
                    or os.path.isdir(full)
                    or is_secret(name)
                    or TEAM_FILES.search(name)
                ):
                    return ""
            return "staging the task's files in its worktree"
        if sub == "commit":
            name = rest[1] if len(rest) == 2 and rest[0] in ("-F", "--file") else (
                rest[0].split("=", 1)[1] if len(rest) == 1 and rest[0].startswith("--file=") else "")
            if name and approved_key(name, directory) == key:
                return "the commit of the task with its approved message"
            return ""
        if sub == "push" and rest in (["-u", "origin", branch], ["--set-upstream", "origin", branch], ["origin", branch]):
            return "the push of the task branch"
        if sub == "pull" and rest == ["--ff-only", "origin", branch]:
            return "a fast-forward of the task branch to its remote"
        return ""
    if not base_clone(directory):
        return ""
    if sub == "merge":
        base = current_branch(directory, verdict)
        if base and rest == ["--ff-only", f"origin/{base}"]:
            return "a fast-forward of the base clone"
        return ""
    if sub == "worktree" and rest[:1] == ["add"]:
        args = rest[1:]
        if len(args) == 4 and args[1] == "-b" and re.fullmatch(r"origin/[\w./-]+", args[3]):
            target, branch = args[0], args[2]
        elif len(args) == 2 and not args[0].startswith("-") and not args[1].startswith("-"):
            target, branch = args
        else:
            return ""
        full = resolve(target, directory)
        if (
            os.path.dirname(full) == worktree_dir()
            and not os.path.exists(full)
            and card_of_branch(branch)
            and os.path.basename(full).endswith("-" + branch.removeprefix("feature/"))
        ):
            return "the worktree of the approved card"
        return ""
    if sub == "worktree" and len(rest) == 2 and rest[0] == "remove" and not rest[1].startswith("-"):
        full = resolve(rest[1], directory)
        card = card_of_branch(current_branch(full, verdict) or "") if os.path.dirname(full) == worktree_dir() else None
        if card and card[1] == "DONE":
            return "the removal of the worktree of a merged task"
        return ""
    if sub == "branch" and len(rest) == 2 and rest[0] == "-d":
        card = card_of_branch(rest[1])
        if card and card[1] == "DONE" and current_branch(directory, verdict) != rest[1]:
            return "the removal of the branch of a merged task"
    return ""


GH_OPTIONS = {
    "-R": "--repo", "--repo": "--repo", "-B": "--base", "--base": "--base", "-H": "--head", "--head": "--head",
    "-t": "--title", "--title": "--title", "-F": "--body-file", "--body-file": "--body-file",
}


def gh_options(args: list[str]) -> tuple[dict[str, str], list[str], set[str]] | None:
    """The options of a gh pr call as {long name: value}, its plain words and its switches.
    None when an option is unknown or repeated."""
    options: dict[str, str] = {}
    words: list[str] = []
    switches: set[str] = set()
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--draft", "-d"):
            switches.add("--draft")
            i += 1
            continue
        if not arg.startswith("-"):
            words.append(arg)
            i += 1
            continue
        name, glued, value = arg.partition("=")
        key = GH_OPTIONS.get(name if glued and arg.startswith("--") else arg)
        if key is None or key in options:
            return None
        if glued and arg.startswith("--"):
            options[key] = value
            i += 1
        elif i + 1 < len(args):
            options[key] = args[i + 1]
            i += 2
        else:
            return None
    return options, words, switches


def standard_gh(argv: list[str], cwd: str, verdict: Verdict) -> str:
    """The standard step of /task this gh call is, when it has exactly the standard form; empty otherwise."""
    if verdict.agent or len(argv) < 3 or any(COMPUTED.search(arg) for arg in argv):
        return ""
    if argv[1] == "api":
        args = [arg for arg in argv[2:]]
        for method in (["-X", "POST"], ["--method", "POST"]):
            if args[:2] == method:
                args = args[2:]
        if (
            len(args) == 3
            and re.fullmatch(r"/?repos/Acme/[\w.-]+/pulls/\d+/comments/\d+/replies", args[0])
            and args[1] == "-F"
            and args[2].startswith("body=@")
            and approved_key(args[2][len("body=@"):], cwd)
        ):
            return "an approved reply in a review thread"
        return ""
    if argv[1] != "pr":
        return ""
    parsed = gh_options(argv[3:])
    if parsed is None:
        return ""
    options, words, switches = parsed
    repo = options.get("--repo", "Acme/x")
    if not re.fullmatch(r"Acme/[\w.-]+", repo):
        return ""
    key = approved_key(options.get("--body-file", ""), cwd)
    if not key:
        return ""
    command = argv[2]
    if command == "create" and not words and set(options) == {"--repo", "--base", "--head", "--title", "--body-file"}:
        card = card_of_branch(options["--head"])
        if card and card[0] == key and approved_title(options["--title"], key) and not PROTECTED_BRANCH.match(options["--head"]):
            return "the pull request of the task with its approved title and body"
        return ""
    if switches or len(words) != 1 or not words[0].isdigit():
        return ""
    if command == "comment" and set(options) <= {"--repo", "--body-file"}:
        return "an approved comment on the pull request"
    if command == "edit" and set(options) <= {"--repo", "--body-file", "--title"}:
        if "--title" not in options or approved_title(options["--title"], key):
            return "an approved new text of the pull request"
    return ""


def git_commit(rest: list[str], directory: str, assignments: list[str], wrappers: set[str], verdict: Verdict) -> None:
    verdict.ask_write("git commit: only after the developer approved the exact message.")
    if any(a.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_")) for a in assignments):
        verdict.add(DENY, "git commit with an identity override. Commits go out under the developer's git identity only.")
    if "xargs" in wrappers:
        verdict.add(DENY, "git commit through xargs: the guard cannot see its arguments.")
    if verdict.staged:
        verdict.add(DENY, "Staging and committing in one command line. Stage in one call and commit in the next, so that the staged files are checked before the commit.")
    if verdict.head_moved:
        verdict.add(DENY, "The same command line moves HEAD and commits. Switch the branch in one call and commit in the next.")
    messages: list[str] = []
    unreadable = ""
    reuse = False
    paths = False
    i = 0
    while i < len(rest):
        arg = rest[i]
        nxt = rest[i + 1] if i + 1 < len(rest) else None
        if arg == "--":
            paths = paths or i + 1 < len(rest)
            break
        if arg == "--no-verify":
            verdict.add(DENY, "git commit --no-verify skips the team's hooks.")
        elif arg == "--author" or arg.startswith("--author="):
            verdict.add(DENY, "git commit --author. Commits go out under the developer's git identity only.")
        elif arg == "--amend":
            verdict.add(ASK, "git commit --amend rewrites a commit: never one that is already pushed.")
        elif arg in ("--trailer", "--date", "--cleanup", "-t", "--template", "--pathspec-from-file", "-S", "--gpg-sign"):
            if arg == "--date":
                verdict.add(ASK, "git commit --date sets another date on the commit.")
            if arg not in ("-S", "--gpg-sign"):
                i += 1
        elif arg in ("--all", "--include", "--only", "--interactive", "--patch"):
            verdict.add(DENY, f"git commit {arg} stages while it commits. Stage in one call and commit in the next.")
        elif arg in ("--no-edit", "--fixup", "--squash", "--reuse-message", "--reedit-message") or arg.startswith(("--fixup=", "--squash=", "--reuse-message=")):
            reuse = True
            if arg in ("--fixup", "--squash", "--reuse-message", "--reedit-message"):
                i += 1
        elif arg in ("-m", "--message") and nxt is not None:
            messages.append(nxt)
            i += 1
        elif arg.startswith("--message="):
            messages.append(arg.split("=", 1)[1])
        elif arg in ("-F", "--file") or arg.startswith("--file="):
            name = arg.split("=", 1)[1] if arg.startswith("--file=") else nxt
            if not arg.startswith("--file="):
                i += 1
            if name == "-":
                body = stdin_body(verdict, "commit")
                if body is None or not body[1]:
                    unreadable = "its message comes from standard input"
                else:
                    messages.append(body[0])
            elif name is None or COMPUTED.search(name):
                unreadable = "the name of its message file is computed"
            else:
                text = read_text_file(name, directory)
                if text is None:
                    unreadable = f"the message file '{name}' cannot be read"
                else:
                    messages.append(text)
                    key = unapproved(name, directory)
                    if key:
                        verdict.add(DENY, UNAPPROVED.format(name=name, key=key))
        elif re.fullmatch(r"-[A-Za-z]+", arg):
            if "n" in arg:
                verdict.add(DENY, "git commit -n (no-verify) skips the team's hooks.")
            if set(arg[1:]) & set("aiop"):
                verdict.add(DENY, f"git commit {arg} stages while it commits. Stage in one call and commit in the next.")
            if arg.endswith("m") and nxt is not None:
                messages.append(nxt)
                i += 1
            elif arg.endswith("F") and nxt is not None:
                text = None if nxt == "-" or COMPUTED.search(nxt) else read_text_file(nxt, directory)
                if text is None:
                    unreadable = "its message file cannot be read"
                else:
                    messages.append(text)
                i += 1
            elif arg.endswith(("C", "c")) and nxt is not None:
                reuse = True
                i += 1
        elif not arg.startswith("-"):
            paths = True
        i += 1
    if paths:
        verdict.add(DENY, "git commit with file names stages while it commits. Stage in one call and commit in the next.")
    branch = current_branch(directory, verdict)
    if branch and PROTECTED_BRANCH.match(branch):
        verdict.add(DENY, f"git commit on the protected branch '{branch}'. Create the task branch first.")
    elif not branch:
        verdict.add(DENY, "git commit: the guard cannot tell which branch it lands on. Use `git -C <repository> commit` with a plain path.")
    expanded = [expand(message, verdict) for message in messages]
    if unreadable:
        verdict.add(DENY, f"git commit: {unreadable}, so the guard cannot check it. Write the message to a file and use `git commit -F <file>`.")
    elif messages and not all(literal for _, literal in expanded):
        verdict.add(DENY, "The commit message is computed when the command runs (a variable or a command in it), so the guard cannot check it. Write it to a file and use `git commit -F <file>`.")
    elif messages and own_repo(directory, verdict):
        message = "\n\n".join(text for text, _ in expanded)
        scan_text(message, verdict, "The commit message")
        verdict.add(ASK, "git commit into the local history of this working folder.")
        show(verdict, "Commit message", message)
    elif messages:
        message = "\n\n".join(text for text, _ in expanded)
        check_message(message, verdict, "The commit message")
        if not TEAM_TRAILER.search(message):
            verdict.add(DENY, "The commit message has no 'Co-Authored-By: Claude <noreply@anthropic.com>' trailer. Team rule: a commit made with an agent keeps it.")
        if not COMMIT_SUBJECT.match(message.lstrip()):
            verdict.add(ASK, "The commit subject is neither '<type>(PROJ-<n>): <subject>' nor 'PROJ-<n>: <sentence>': check the repository's style (kb/repos).")
        show(verdict, "Commit message", message)
    elif not reuse:
        verdict.add(DENY, "git commit without a message on the command line would open an editor. Write the message to a file and use `git commit -F <file>`.")
    staged = git_out(directory, verdict, "diff", "--cached", "--name-only")
    if staged:
        for name in staged.split("\n"):
            if name and SECRET_PATH.search(name):
                verdict.add(DENY, f"The staged file '{name}' looks like a secrets file.")
            if name and TEAM_FILES.search(name):
                verdict.add(ASK, f"The staged file '{name}' is a team agent or CI file: it needs a separate task and the developer's consent.")
    diff = git_out(directory, verdict, "diff", "--cached", "--no-color", "-U0")
    if diff:
        added = "\n".join(line[1:] for line in diff[:2_000_000].split("\n") if line.startswith("+") and not line.startswith("+++"))
        scan_text(added, verdict, "The staged change")
        for pattern, name in FRAMEWORK_MARKERS:
            found = None if own_repo(directory, verdict) else pattern.search(added)
            if found:
                verdict.add(ASK, f"The staged change holds {name} ('{found.group(0)}'). Check that nothing of this working folder is being committed.")


def git_push(rest: list[str], directory: str, wrappers: set[str], verdict: Verdict) -> None:
    if own_repo(directory, verdict):
        verdict.add(DENY, "git push from the working folder's own repository: its history is local and is never published.")
    verdict.ask_write("git push: only after the developer approved it, and only a task branch.")
    if "xargs" in wrappers:
        verdict.add(DENY, "git push through xargs: the guard cannot see what is pushed.")
    if verdict.head_moved:
        verdict.add(DENY, "The same command line moves HEAD and pushes. Switch the branch in one call and push in the next.")
    positional: list[str] = []
    i = 0
    while i < len(rest):
        arg = rest[i]
        if arg in ("-o", "--push-option", "--repo", "--receive-pack", "--exec"):
            i += 2
            continue
        if arg.startswith("--force") or arg in ("--mirror", "--all", "--prune", "--branches"):
            verdict.add(DENY, f"git push {arg} is never used here.")
        elif arg in ("--delete", "--no-verify", "--tags", "--follow-tags"):
            verdict.add(DENY, f"git push {arg} is never used here.")
        elif re.fullmatch(r"-[A-Za-z]+", arg):
            if "f" in arg:
                verdict.add(DENY, "git push -f (force) is never used here.")
            if "d" in arg:
                verdict.add(DENY, "git push -d (delete a remote branch) is never used here.")
        elif not arg.startswith("-"):
            positional.append(arg)
        i += 1
    remote = positional[0] if positional else "origin"
    if remote != "origin":
        verdict.add(ASK, f"git push to the remote '{remote}', not origin.")
    refspecs = positional[1:]
    if "tag" in refspecs:
        verdict.add(DENY, "git push of a tag: tags are set by the release owner.")
    targets: list[str | None] = []
    for spec in refspecs:
        if COMPUTED.search(spec) or any(ch in spec for ch in "*?"):
            verdict.add(DENY, f"git push with the target '{spec}', which is computed when the command runs. Name the task branch literally.")
            continue
        if spec.startswith("+"):
            verdict.add(DENY, "git push with a '+' refspec is a force-push.")
            spec = spec[1:]
        if ":" in spec:
            source, target = spec.split(":", 1)
            if not source:
                verdict.add(DENY, "git push with an empty source deletes the remote branch.")
        else:
            target = spec
        if target.startswith("refs/tags/"):
            verdict.add(DENY, "git push of a tag: tags are set by the release owner.")
            continue
        target = target.removeprefix("refs/heads/")
        targets.append(current_branch(directory, verdict) if target in ("HEAD", "@") else target)
    if not refspecs:
        targets.append(current_branch(directory, verdict))
    for target in targets:
        if target is None or target == "HEAD":
            verdict.add(DENY, "git push: the guard cannot tell which branch is pushed. Use `git -C <repository> push -u origin <task branch>`.")
        elif PROTECTED_BRANCH.match(target):
            verdict.add(DENY, f"git push to the protected branch '{target}'. Only task branches are pushed; changes reach it through a pull request.")
        elif not COMPUTED.search(directory) and git_out(directory, verdict, "rev-parse", "-q", "--verify", f"refs/tags/{target}"):
            verdict.add(DENY, f"git push of '{target}', which is a tag: tags are set by the release owner.")


GIT_READ = {
    "status", "log", "diff", "show", "fetch", "blame", "rev-parse", "ls-files", "ls-remote", "ls-tree", "describe",
    "shortlog", "grep", "cat-file", "rev-list", "for-each-ref", "check-ignore", "check-attr", "merge-base", "name-rev",
    "count-objects", "diff-tree", "diff-index", "diff-files", "var", "version", "help", "show-ref", "whatchanged",
    "cherry", "range-diff", "verify-commit", "verify-tag", "show-branch", "annotate", "--version", "--help", "archive",
}
GIT_INDEX = {"add", "rm", "mv", "stage", "restore", "reset", "apply", "update-index", "read-tree", "checkout-index", "stash"}
GIT_HEAD = {"switch", "checkout", "reset", "merge", "rebase", "pull", "cherry-pick", "revert", "am", "bisect", "stash"}
GIT_BRANCH_WRITE_FLAGS = {
    "-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy", "-f", "--force", "-u", "--set-upstream-to",
    "--unset-upstream", "--edit-description", "--track", "-t",
}
GIT_BRANCH_LIST_FLAGS = {"--list", "-l", "--contains", "--no-contains", "--merged", "--no-merged", "--points-at", "-a", "-r", "--all", "--remotes", "--show-current"}


def check_git(argv: list[str], cwd: str, assignments: list[str], wrappers: set[str], verdict: Verdict) -> None:
    directory = cwd
    other_tree = False
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg == "-C" and i + 1 < len(argv):
            directory = os.path.normpath(os.path.join(directory, os.path.expanduser(argv[i + 1])))
            i += 2
        elif arg == "-c" and i + 1 < len(argv):
            key = argv[i + 1].split("=", 1)[0].lower()
            if CONFIG_DENY.match(key):
                verdict.add(DENY, f"git -c {key}: the identity, the remotes, the hooks path and aliases are never overridden.")
            if GIT_EXEC_KEYS.match(key) and argv[i + 1].partition("=")[2].strip() not in GIT_EXEC_SAFE:
                verdict.add(DENY, f"git -c {key} runs another program through git, where the guard cannot read it.")
            i += 2
        elif arg in ("--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env") and i + 1 < len(argv):
            other_tree = other_tree or arg in ("--git-dir", "--work-tree")
            i += 2
        elif arg.startswith(("--git-dir=", "--work-tree=")):
            other_tree = True
            i += 1
        elif arg.startswith("-") and arg not in ("--version", "--help"):
            i += 1
        else:
            break
    sub = argv[i] if i < len(argv) else ""
    rest = argv[i + 1:]
    flags = {a for a in rest if a.startswith("-")}
    if not other_tree and not assignments and not wrappers:
        verdict.standard = standard_git(argv, directory, verdict) or verdict.standard
    words = [a for a in rest if not a.startswith("-")]
    if sub in ("diff", "grep", "show", "cat-file", "blame", "archive", "log", "difftool", "stash") and any(is_secret(word) for word in words):
        verdict.add(DENY, f"git {sub} on a secrets file prints what is in it. Secret files are neither read nor written by Claude.")
    if sub.startswith("credential"):
        verdict.add(DENY, f"git {sub} reads or stores credentials.")
    for arg in rest:
        if arg.startswith(("--upload-pack", "--receive-pack", "--exec=", "--ext-diff", "--open-files-in-pager")) or (sub == "grep" and re.match(r"^-O.", arg)):
            verdict.add(DENY, f"git {sub} {arg.split('=')[0]} runs another program through git, where the guard cannot read it.")
    if sub == "fetch" and any(":" in word and "://" not in word and "@" not in word for word in words[1:]):
        target = next(word.split(":", 1)[1] for word in words[1:] if ":" in word and "://" not in word and "@" not in word)
        if PROTECTED_BRANCH.match(target.removeprefix("refs/heads/")):
            verdict.add(DENY, f"git fetch with the refspec ':{target}' moves the protected local branch.")
        else:
            verdict.add(ASK, "git fetch with a refspec moves a local branch.")
    if sub in GIT_READ or not sub:
        return
    if sub in ("add", "stage") and any(is_secret(word) for word in words):
        verdict.add(DENY, "git add of a secrets file. Secrets are never committed.")
    if any(a.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for a in assignments):
        other_tree = True
    if other_tree and sub in ("commit", "push"):
        verdict.add(DENY, f"git {sub} with --git-dir or --work-tree: the guard cannot tell the repository. Use `git -C <repository>`.")
    if sub in ("commit", "push") and verdict.agent in PIPELINE_AGENTS:
        verdict.add(DENY, f"git {sub} by the {verdict.agent}: publishing is the orchestrator's step, after the developer approved the exact texts.")
    if sub == "commit":
        git_commit(rest, directory, assignments, wrappers, verdict)
    elif sub == "push":
        git_push(rest, directory, wrappers, verdict)
    elif sub in ("send-pack", "http-push"):
        verdict.add(DENY, f"git {sub} pushes below the checks of git push.")
    elif sub == "remote":
        if words and words[0] not in ("show", "get-url", "update", "prune"):
            verdict.add(DENY, f"git remote {words[0]}: the remotes of the team repositories are never changed.")
    elif sub == "branch":
        if flags & GIT_BRANCH_WRITE_FLAGS or (words and not flags & GIT_BRANCH_LIST_FLAGS):
            verdict.ask_write("git branch that creates, moves or deletes a branch.")
            if flags & {"-f", "--force", "-m", "-M", "--move"}:
                verdict.head_moved = True
    elif sub == "config":
        for option in ("--file", "-f", "--blob"):
            if option in rest and rest.index(option) + 1 < len(rest):
                words = [word for word in words if word != rest[rest.index(option) + 1]]
        reads = {"--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin", "--show-scope", "--get-urlmatch"}
        if not (flags & reads or len(words) <= 1):
            key = words[0].lower() if words else ""
            if CONFIG_DENY.match(key) or flags & {"--global", "--system"}:
                verdict.add(DENY, "git config that changes the identity, a remote, a hook, an alias or a global setting.")
            else:
                verdict.add(ASK, "git config that changes a setting.")
        elif flags & {"--unset", "--unset-all", "--remove-section", "--rename-section", "--add", "--replace-all", "-e", "--edit"}:
            verdict.add(ASK, "git config that changes a setting.")
    elif sub == "tag":
        if words or flags & {"-d", "--delete", "-a", "-s", "-f", "--force"}:
            if not flags & {"-l", "--list", "-n", "--contains", "--points-at", "--merged", "--no-merged", "-v", "--verify"}:
                verdict.add(ASK, "git tag that creates or deletes a tag. Tags are set by the release owner.")
    elif sub in ("stash", "worktree", "reflog", "submodule", "notes", "bisect"):
        if sub == "stash" and not words:
            verdict.add(ASK, "git stash moves the working tree changes away.")
            verdict.staged = verdict.head_moved = True
        elif words and words[0] not in ("list", "show", "status"):
            verdict.ask_write(f"git {sub} {words[0]} changes the repository.")
            if sub in ("stash", "bisect"):
                verdict.staged = verdict.head_moved = True
    elif sub == "symbolic-ref":
        if len(words) > 1 or flags & {"-d", "--delete"}:
            verdict.add(DENY, "git symbolic-ref that rewrites a ref.")
    elif sub in ("filter-branch", "filter-repo", "update-ref", "replace"):
        verdict.add(DENY, f"git {sub} rewrites history or refs.")
    elif sub == "clean":
        if any("f" in f for f in flags if not f.startswith("--")) or "--force" in flags:
            verdict.add(DENY, "git clean -f deletes untracked files (also denied by the team's own settings).")
        else:
            verdict.add(ASK, "git clean.")
    else:
        if sub == "reset":
            verdict.add(ASK, "git reset" + (" --hard discards work." if "--hard" in flags else "."))
        else:
            verdict.ask_write(f"git {sub} changes the repository, the index or the working tree: only on the developer's word.")
        if sub in GIT_INDEX:
            verdict.staged = True
        if sub in GIT_HEAD:
            verdict.head_moved = True


# ---------------------------------------------------------------- other programs


def first_words(argv: list[str], with_arg: set[str], count: int = 2) -> list[str]:
    words: list[str] = []
    i = 1
    while i < len(argv) and len(words) < count:
        arg = argv[i]
        if arg in with_arg:
            i += 2
            continue
        if arg.startswith("-"):
            i += 1
            continue
        words.append(arg)
        i += 1
    return words


def gh_text(argv: list[str], cwd: str, command: str, verdict: Verdict) -> tuple[str, bool, bool]:
    """The title and body of a gh pr command. Returns (text, a body was given, the text could be read)."""
    parts: list[str] = []
    body_seen = False
    readable = True
    i = 0
    while i < len(argv):
        arg = argv[i]
        key, _, glued = arg.partition("=")
        value = glued if "=" in arg and arg.startswith("--") else (argv[i + 1] if i + 1 < len(argv) else None)
        if key in ("--body", "-b", "--title", "-t") and value is not None:
            text, literal = expand(value, verdict)
            parts.append(text)
            readable = readable and literal
            body_seen = body_seen or key in ("--body", "-b")
        elif key in ("--body-file", "-F") and value is not None:
            body_seen = True
            if value == "-":
                body = stdin_body(verdict, "gh")
                if body is None or not body[1]:
                    readable = False
                else:
                    parts.append(body[0])
            elif COMPUTED.search(value):
                readable = False
            else:
                text = read_text_file(value, cwd)
                if text is None:
                    readable = False
                else:
                    parts.append(text)
                    key = unapproved(value, cwd)
                    if key:
                        verdict.add(DENY, UNAPPROVED.format(name=value, key=key))
        i += 1
    return "\n".join(parts), body_seen, readable


REVIEW_BOT_WORKFLOW = "code_review_bot.yml"


def review_bot_run(argv: list[str]) -> bool:
    """The one form of gh workflow run that may be asked for: the team's review bot on one pull request,
    `gh workflow run code_review_bot.yml --repo Acme/<repository> -f pr_number=<number>`.
    It does not review a draft by itself; /task starts it on the draft before the pull request is marked ready."""
    if argv[1:4] != ["workflow", "run", REVIEW_BOT_WORKFLOW]:
        return False
    options: dict[str, str] = {}
    rest = argv[4:]
    i = 0
    while i < len(rest):
        key = {"-R": "--repo", "--repo": "--repo", "-f": "-f", "--raw-field": "-f", "-F": "-f", "--field": "-f"}.get(rest[i])
        if key is None or key in options or i + 1 >= len(rest):
            return False
        options[key] = rest[i + 1]
        i += 2
    return (
        set(options) == {"--repo", "-f"}
        and bool(re.fullmatch(r"Acme/[\w.-]+", options["--repo"]))
        and bool(re.fullmatch(r"pr_number=\d+", options["-f"]))
    )


def check_gh(argv: list[str], cwd: str, verdict: Verdict) -> None:
    words = first_words(argv, {"-R", "--repo", "--hostname"})
    group = words[0] if words else ""
    command = words[1] if len(words) > 1 else ""
    read = {
        "pr": {"list", "view", "diff", "checks", "status"},
        "issue": {"list", "view", "status"},
        "repo": {"view", "list"},
        "run": {"list", "view", "watch"},
        "workflow": {"list", "view"},
        "release": {"list", "view"},
        "label": {"list"},
        "ruleset": {"list", "view", "check"},
        "cache": {"list"},
        "project": {"list", "view", "item-list", "field-list"},
        "org": {"list"},
        "config": {"get", "list"},
        "auth": {"status"},
    }
    if group in ("search", "browse", "status", "help", "version", "attestation", "completion", "") or "--help" in argv:
        return
    if group in ("api", "pr") and argv[1] == group:
        verdict.standard = standard_gh(argv, cwd, verdict) or verdict.standard
    if group == "api":
        check_gh_api(argv, cwd, verdict)
        return
    if group == "auth" and command == "status" and ({"--show-token", "-t"} & set(argv)):
        verdict.add(DENY, "gh auth status --show-token prints the GitHub token.")
        return
    if group in read and command in read[group]:
        return
    if group == "pr" and command in ("create", "comment", "review", "edit", "ready", "close", "reopen", "checkout", "update-branch"):
        verdict.ask_write(f"gh pr {command}: only after the developer approved the exact text.")
        if verdict.agent in PIPELINE_AGENTS:
            verdict.add(DENY, f"gh pr {command} by the {verdict.agent}: publishing is the orchestrator's step, after the developer approved the exact texts.")
        if command == "review" and any(a in ("--approve", "-a") or (a.startswith("--approve=") and not a.endswith(("=false", "=0"))) for a in argv):
            verdict.add(DENY, "gh pr review --approve: Claude never approves a pull request.")
        if command == "checkout":
            verdict.head_moved = True
        if command in ("create", "comment", "review", "edit"):
            text, body_seen, readable = gh_text(argv, cwd, command, verdict)
            if not readable:
                verdict.add(DENY, f"gh pr {command}: its text is computed when the command runs or its file cannot be read, so the guard cannot check it. Write the text to a file and use `--body-file <file>`.")
            elif command in ("comment", "review") and not body_seen and "--web" not in argv:
                verdict.add(DENY, f"gh pr {command} without a text on the command line would open an editor. Use `--body-file <file>`.")
            elif command == "create" and not body_seen and not {"--fill", "--fill-first", "--fill-verbose", "--web", "-f", "-w"} & set(argv):
                verdict.add(DENY, "gh pr create without a body would open an editor. Use `--body-file <file>`.")
            if text:
                check_message(text, verdict, f"The text of gh pr {command}")
                show(verdict, f"Text of gh pr {command}", text)
            if command == "create" and body_seen and readable and "Generated with [Claude Code]" not in text:
                verdict.add(ASK, "The pull request body has no Claude Code footer. Team rule: a pull request made with an agent keeps it.")
        return
    if group == "repo" and command == "clone":
        verdict.add(ASK, "gh repo clone downloads a repository.")
        return
    if group == "workflow" and command == "run" and review_bot_run(argv):
        verdict.add(ASK, "gh workflow run of the review bot on a draft pull request: it spends the team's model budget. The developer decides each run.")
        if verdict.agent:
            verdict.add(DENY, f"gh workflow run by the {verdict.agent}: starting the review bot is the orchestrator's step.")
        return
    if group in ("release", "run") and command == "download":
        verdict.add(ASK, f"gh {group} download.")
        return
    reason = {
        ("pr", "merge"): "Claude never merges: the developer or a teammate does.",
        ("auth", "token"): "it prints the GitHub token.",
    }.get((group, command), "GitHub is written only through an approved commit, push, pull request or review reply.")
    verdict.add(DENY, f"gh {group} {command}: {reason}")


def check_gh_api(argv: list[str], cwd: str, verdict: Verdict) -> None:
    method = None
    fields: list[str] = []
    readable = True
    endpoint = ""
    i = argv.index("api") + 1
    while i < len(argv):
        arg = argv[i]
        nxt = argv[i + 1] if i + 1 < len(argv) else ""
        if arg in ("-X", "--method") and nxt:
            method = nxt.upper()
            i += 2
            continue
        if arg.startswith("-X") and len(arg) > 2:
            method = arg[2:].upper()
        elif arg.startswith("--method="):
            method = arg.split("=", 1)[1].upper()
        elif arg in ("-f", "-F", "--field", "--raw-field", "--input") or arg.startswith(("--field=", "--raw-field=", "--input=")):
            if "=" in arg and arg.startswith("--"):
                value = arg.split("=", 1)[1]
                arg = arg.split("=", 1)[0]
            else:
                value = nxt
                i += 1
            if arg == "--input":
                text = stdin_body(verdict, "gh") if value == "-" else None
                content = text[0] if text and text[1] else (None if value == "-" else read_text_file(value, cwd))
            else:
                name, _, content = value.partition("=")
                if arg in ("-F", "--field") and content.startswith("@"):
                    key = unapproved(content[1:], cwd) if content != "@-" else ""
                    if key:
                        verdict.add(DENY, UNAPPROVED.format(name=content[1:], key=key))
                    content = read_text_file(content[1:], cwd) if content != "@-" else None
                elif content is not None:
                    content, literal = expand(content, verdict)
                    readable = readable and literal
                if content is not None:
                    content = f"{name}={content}"
            if content is None:
                readable = False
            else:
                fields.append(content)
        elif arg in ("-H", "--header", "-q", "--jq", "-t", "--template", "--hostname", "--cache", "-p", "--preview"):
            i += 2
            continue
        elif not arg.startswith("-") and not endpoint:
            endpoint = arg
        i += 1
    text = "\n".join(fields)
    if endpoint.strip("/") == "graphql":
        if not readable:
            verdict.add(DENY, "gh api graphql: the query comes from a file or a value the guard cannot read.")
        elif re.search(r"\bmutation\b", text):
            verdict.add(DENY, "gh api graphql with a mutation.")
        return
    method = method or ("POST" if fields or not readable else "GET")
    if method == "GET":
        return
    path = endpoint.split("?", 1)[0].rstrip("/")
    if method == "POST" and re.search(r"/pulls/\d+/(?:comments(?:/\d+/replies)?|reviews)$|/issues/\d+/comments$", path):
        verdict.ask_write("gh api: a reply or comment on a pull request, only after the developer approved the exact text.")
        if not readable:
            verdict.add(DENY, "gh api: the text of the comment is computed or its file cannot be read, so the guard cannot check it.")
        if re.search(r"(?i)\bevent\b\W{0,12}APPROVE\b", text):
            verdict.add(DENY, "gh api: an approving review. Claude never approves a pull request.")
        check_message(text, verdict, "The text of the comment")
        if text:
            show(verdict, "Text of the comment", text)
    else:
        verdict.add(DENY, f"gh api {method} {endpoint}: GitHub is written only through an approved commit, push, pull request or review reply.")


AWS_GLOBAL_WITH_ARG = {
    "--profile", "--region", "--output", "--query", "--endpoint-url", "--ca-bundle", "--cli-read-timeout",
    "--cli-connect-timeout", "--color", "--cli-binary-format", "--page-size", "--max-items", "--starting-token",
}
AWS_SECRET_OPS = re.compile(
    r"^(?:secretsmanager (?:get-secret-value|batch-get-secret-value|get-random-password)"
    r"|ecr(?:-public)? get-(?:login-password|authorization-token|login)"
    r"|codeartifact get-authorization-token"
    r"|sts (?:assume-role\S*|get-session-token|get-federation-token)"
    r"|sso get-role-credentials"
    r"|apigateway get-api-keys?"
    r"|bedrock-agentcore\S* get-(?:resource-api-key|resource-oauth2-token|workload-access-token\S*)"
    r"|redshift\S* get-(?:cluster-)?credentials\S*"
    r"|rds generate-db-auth-token"
    r"|cognito-idp describe-user-pool-client"
    r"|eks get-token"
    r"|cognito-identity get-credentials-for-identity"
    r"|kms decrypt"
    r"|configure (?:get|export-credentials|set|import|sso\S*)"
    r"|rds generate-db-auth-token"
    r"|s3 presign)$"
)
AWS_READ_OPS = re.compile(
    r"^(?:\S+ (?:describe-\S+|list-\S+|get-\S+|batch-get-\S+|lookup-\S+|search-\S+|head-\S+|scan|query|help)"
    r"|logs (?:filter-log-events|tail|start-query|stop-query|start-live-tail)"
    r"|s3 ls"
    r"|configure (?:list|list-profiles)"
    r"|appconfigdata start-configuration-session"
    r"|sts get-caller-identity)$"
)


def check_aws(argv: list[str], verdict: Verdict) -> None:
    words = first_words(argv, AWS_GLOBAL_WITH_ARG)
    if not words or words[0] == "help" or "--version" in argv:
        return
    operation = " ".join(words[:2]) if len(words) > 1 else words[0]
    if any(arg.startswith("--with-dec") for arg in argv):
        verdict.add(DENY, "aws ... --with-decryption prints a secret value.")
    if AWS_SECRET_OPS.match(operation):
        verdict.add(DENY, f"aws {operation} reads or creates credentials. Secrets are never read by Claude.")
    elif operation in ("sso login", "sso logout"):
        verdict.add(ASK, f"aws {operation}: the developer signs in.")
    elif operation in ("lambda get-function-configuration", "lambda get-function"):
        verdict.add(ASK, f"aws {operation} prints the function's environment variables, which may hold secrets.")
    elif operation == "s3api get-object":
        verdict.add(ASK, "aws s3api get-object downloads an object.")
    elif operation == "s3 cp" and len([a for a in argv if a.startswith("s3://")]) == 1 and argv[argv.index("cp") + 1:][:1] and argv[argv.index("cp") + 1].startswith("s3://"):
        verdict.add(ASK, "aws s3 cp from a bucket downloads an object.")
    elif not AWS_READ_OPS.match(operation):
        verdict.add(DENY, f"aws {operation} is not on the read list. AWS is read-only for Claude: describe, list, get, logs and s3 ls.")


def check_terraform(argv: list[str], verdict: Verdict) -> None:
    words = [a for a in argv[1:] if not a.startswith("-")]
    sub = words[0] if words else ""
    if sub in ("fmt", "validate", "version", "get", "") or "-help" in argv or "--help" in argv:
        return
    if sub == "providers" and "lock" not in words:
        return
    if sub == "init" and "-backend=false" in argv:
        return
    if sub in ("output", "show", "graph", "test") or (sub == "state" and len(words) > 1 and words[1] in ("list", "show")):
        verdict.add(ASK, f"terraform {sub} reads the remote state or runs tests: the developer decides.")
        return
    verdict.add(DENY, f"terraform {sub}: only fmt, validate and init -backend=false are run here. Plan and apply are the developer's or CI's.")


def check_kubectl(argv: list[str], verdict: Verdict) -> None:
    words = first_words(argv, {"-n", "--namespace", "--context", "--kubeconfig", "-l", "--selector", "-o", "--output", "-c", "--container"}, 4)
    sub = words[0] if words else ""
    if sub in ("get", "describe", "logs", "top", "version", "api-resources", "api-versions", "explain", "cluster-info", ""):
        kinds = [part for word in words[1:] for part in word.split(",")]
        if sub in ("get", "describe") and any(re.match(r"^secrets?(?:[/.]|$)", kind) for kind in kinds):
            verdict.add(DENY, "kubectl get secret prints secret values.")
        return
    if sub == "config" and len(words) > 1 and words[1] in ("current-context", "get-contexts", "get-clusters"):
        return
    if sub == "auth" and len(words) > 1 and words[1] == "can-i":
        return
    if sub == "config" and len(words) > 1 and words[1] == "view":
        verdict.add(ASK, "kubectl config view may print credentials.")
        return
    verdict.add(DENY, f"kubectl {sub}: clusters are read-only for Claude.")


LK_READ_VERBS = {"list", "ls", "logs", "status", "versions", "describe", "info", "get"}
LK_WRITE_VERBS = {
    "create", "delete", "update", "deploy", "rollback", "restart", "remove", "add", "set", "join", "publish", "mute", "kick",
    "send", "dial", "transfer", "start", "stop", "secrets", "token", "auth", "load-test", "simulate", "egress", "ingress",
}
LK_GLOBAL_WITH_ARG = {"--project", "--url", "--api-key", "--api-secret", "--config", "--subdomain", "-p"}


def check_lk(argv: list[str], verdict: Verdict) -> None:
    words: list[str] = []
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg in LK_GLOBAL_WITH_ARG:
            i += 2
            continue
        if not arg.startswith("-"):
            words.append(arg)
        i += 1
    if not words or {"--help", "-h", "--version"} & set(argv) or words[0] in ("help", "version"):
        return
    head = words[:4]
    if LK_WRITE_VERBS & set(head) or not LK_READ_VERBS & set(head):
        verdict.add(DENY, f"lk {' '.join(words[:3])}: LiveKit Cloud is read-only for Claude. Nothing is created, changed, deployed or deleted there.")


MAKE_DENY = re.compile(
    r"(?:^|[-_])(?:push|deploy\w*|rollback|release|publish)(?:[-_]|$)|^(?:deploy|push|rollback)"
    r"|^smoke_call|^post_deploy_smoke|^test_live_call|(?:ecr|docker)[-_]login|agentcore"
)
MAKE_PASS = re.compile(
    r"^(?:setup|install|venv|pre-commit|test_unit|test_smoke|test|flake8|mypy|check|lint|format|fmt|eval|eval_models|help|clean)$"
)


def check_make(argv: list[str], verdict: Verdict, cwd: str = "") -> None:
    targets: list[str] = []
    i = 1
    while i < len(argv):
        arg = argv[i]
        value = argv[i + 1] if i + 1 < len(argv) else ""
        if arg in ("-f", "--file", "--makefile") or re.match(r"^(?:-f.+|--(?:file|makefile)=)", arg):
            verdict.add(ASK, "make with a Makefile of the caller's choice runs whatever that file says, without the checks the allow list assumes.")
        if arg in ("-C", "--directory") or re.match(r"^(?:-C.+|--directory=)", arg):
            place = value if arg in ("-C", "--directory") else re.sub(r"^(?:-C|--directory=)", "", arg)
            if COMPUTED.search(place) or repo_split(resolve(place, cwd or str(ROOT))) is None:
                verdict.add(ASK, f"make in '{place}': not a team repository or a task worktree, so the Makefile there is not the team's.")
        if arg in ("-C", "-f", "-j", "-I", "-o", "-W", "--directory", "--file", "--makefile", "--jobs"):
            i += 2
            continue
        if OVERRIDE_VARS.match(arg):
            verdict.add(DENY, f"make with {arg.split('=')[0]} switches off a safety check of the team's Makefile.")
        elif not arg.startswith("-") and "=" not in arg:
            targets.append(arg)
        i += 1
    if not targets:
        verdict.add(ASK, "make without a target: the default target is not known to the guard.")
    for target in targets:
        if MAKE_DENY.search(target):
            verdict.add(DENY, f"make {target} pushes, deploys, rolls back or calls a deployed system. Claude never deploys; the developer or Jenkins does.")
        elif not MAKE_PASS.match(target):
            verdict.add(ASK, f"make {target} is not on the list of local checks: the developer decides.")


CLAUDE_OFF = re.compile(
    r"^--(?:settings|dangerously-skip-permissions|allow-dangerously-skip-permissions|permission-mode|setting-sources"
    r"|mcp-config|strict-mcp-config|allowedTools|allowed-tools|disallowedTools|disallowed-tools|bare)(?:=|$)"
)
CLAUDE_READ = {"--version", "-v", "--help", "-h", "doctor"}


def check_claude(argv: list[str], assignments: list[str], verdict: Verdict) -> None:
    """A nested Claude Code run: command-line settings outrank the project's, so it can run without this guard."""
    off = [arg for arg in argv[1:] if CLAUDE_OFF.match(arg)]
    off += [a.split("=")[0] for a in assignments if re.match(r"(?i)^(?:CLAUDE_CODE_\w*(?:DISABLE|SKIP|BYPASS)\w*|DISABLE_\w*HOOKS?\w*|CLAUDE_CONFIG_DIR)=", a)]
    if off:
        verdict.add(DENY, f"claude with {off[0]}: a nested Claude Code run with its own settings or permission mode runs without the guard and the prompts of this folder.")
    elif len(argv) > 1 and not all(arg in CLAUDE_READ for arg in argv[1:]):
        verdict.add(ASK, "A nested Claude Code run: the developer starts sessions.")
    elif len(argv) == 1:
        verdict.add(ASK, "A nested Claude Code run: the developer starts sessions.")


TEAM_HOSTS = re.compile(r"atlassian\.net|jenkins|livekit\.(?:cloud|io)|github\.com|slack\.com|amazonaws\.com|acme\.")
READ_METHODS = ("GET", "HEAD", "OPTIONS")
CURL_VALUE_FLAGS = set("AbcCDeEHKmoPQrtuUwxyYz")


def check_curl(argv: list[str], cwd: str, verdict: Verdict) -> None:
    name = os.path.basename(argv[0])
    text = " ".join(argv)
    urls = [a for a in argv[1:] if re.match(r"^https?://", a)]
    write = False
    for i, arg in enumerate(argv[1:], 1):
        following = argv[i + 1] if i + 1 < len(argv) else ""
        if arg.startswith("--"):
            key, _, value = arg.partition("=")
            if key in ("--request", "--method"):
                if (value or following).upper() not in READ_METHODS:
                    write = True
            elif key.startswith(("--data", "--post-", "--body-", "--form", "--upload")) or key == "--json":
                write = True
            elif key in ("--output", "--output-document") and (value or following):
                check_write(value or following, cwd, verdict, f"{name} into")
        elif name in ("curl", "wget") and arg.startswith("-") and len(arg) > 1:
            cluster = arg[1:]
            for j, ch in enumerate(cluster):
                if name == "curl" and ch == "X":
                    if (cluster[j + 1:] or following).upper() not in READ_METHODS:
                        write = True
                    break
                if name == "curl" and ch in "dFT":
                    write = True
                    break
                if ch == ("o" if name == "curl" else "O"):
                    target = cluster[j + 1:] or following
                    if target:
                        check_write(target, cwd, verdict, f"{name} into")
                    break
                if name == "curl" and ch in CURL_VALUE_FLAGS:
                    break  # the rest of the cluster is this flag's value
        elif name in ("http", "https", "xh"):
            if arg.upper() in ("POST", "PUT", "PATCH", "DELETE") or re.match(r"^[\w.-]+:?=", arg):
                write = True
    if name == "curl" and ({"-G", "--get"} & set(argv)) and not any(a in ("-X", "--request") or a.startswith(("-X", "--request=")) for a in argv):
        write = False  # the data goes into the query string of a GET
    if re.search(r"(?i)jenkins", " ".join(urls)):
        verdict.add(DENY, f"{name} to Jenkins: a request there can start a job. Jenkins is run by the developer.")
    for arg in argv[1:]:
        for used in VAR_USE.finditer(arg):
            if SECRET_VAR_NAME.search(used.group(1)) and not TEAM_HOSTS.search(" ".join(urls)):
                verdict.add(ASK, f"{name} sends the secret in ${used.group(1)} to a host that is not one of the team's systems.")
    if not write:
        return
    local = bool(urls) and all(re.match(r"^https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])(?::\d+)?(?:/|$)", url) for url in urls)
    listing = any(re.search(r"/twirp/livekit\.\w+/(?:List|Get)\w*$", url.split("?")[0]) for url in urls)
    if local or listing:
        return  # a local test server, or a LiveKit read that is a POST by protocol
    if TEAM_HOSTS.search(text):
        verdict.add(DENY, f"{name} with a write request to a team system. Those are read-only for Claude.")
    else:
        verdict.add(ASK, f"{name} sends data out.")


def phrase_in(text: str) -> tuple[str, str] | None:
    for pattern, name in PHRASES:
        found = pattern.search(text)
        if found:
            return name, found.group(0)[:80].replace("\n", " ")
    return None


def scan_hidden(text: str, verdict: Verdict, where: str, cwd: str, phrases: bool = True) -> None:
    """A text that a program may run or act on: an argument with spaces, inline code, a here-string."""
    hit = phrase_in(text) if phrases else None
    if hit:
        verdict.add(DENY, f"{where} carries {hit[0]} ('{hit[1]}') in a place where the guard cannot read it as a command. Run such a command directly, so that it can be judged.")
    found = EMBEDDED_SECRET.search(text)
    if found:
        verdict.add(DENY, f"{where} names the secrets file '{found.group(0)}'. Secret files are neither read nor written by Claude.")
    writes = bool(WRITE_HINT.search(text))
    if writes and GUARD_TEXT.search(text):
        verdict.add(ASK, f"{where} names the settings or the hook of this setup: they are changed only on the developer's word.")
    private = team = ""
    for word in re.findall(r"[\w~.-]*/[\w~./-]+", text)[:60]:
        path = resolve(word, cwd)
        if writes:
            check_place(path, word, verdict, f"{where} names")
        if is_private(path):
            private = word
        elif in_team_repo(path):
            team = word
    if private and team and writes:
        verdict.add(ASK, f"{where} names '{private}' of this working folder and '{team}' inside a team repository. Check the direction: nothing of this folder goes into a team repository.")


def check_python_code(code: str, verdict: Verdict, inline: bool = True, cwd: str = "") -> None:
    cwd = cwd or str(ROOT)
    private = team = ""
    writes = bool(WRITE_HINT.search(code))
    hit = phrase_in(code)
    if hit:
        verdict.add(DENY if inline else ASK, f"Python code that carries {hit[0]} ('{hit[1]}'): the guard cannot read it as a command. If it is only text, write it with the file tools or put the code into a script file.")
    for literal in re.findall(r"['\"]([^'\"\n]{1,200})['\"]", code):
        if SECRET_PATH.search(literal):
            if inline:
                verdict.add(DENY, f"Inline Python that names the secrets file '{literal}'. Use `ls` or `test -f` to see whether it exists; its content is never read by Claude.")
            else:
                verdict.add(ASK, f"A Python script that names the secrets file '{literal}': check that it does not read it.")
        elif inline and "/" in literal and not COMPUTED.search(literal):
            place = resolve(literal, cwd)
            if writes:
                check_place(place, literal, verdict, "Inline Python that names")
            if is_private(place):
                private = literal
            elif in_team_repo(place):
                team = literal
    if private and team and writes:
        verdict.add(ASK, f"Inline Python that names '{private}' of this working folder and '{team}' inside a team repository. Check the direction: nothing of this folder goes into a team repository.")
    if writes and GUARD_TEXT.search(code):
        verdict.add(ASK, "Python that names the settings or the hook of this setup and writes files: they are changed only on the developer's word.")
    statement = r"(?:^|[;\n])\s*" if inline else r"^[ \t]*"
    for found in re.finditer(statement + r"(?:(?:from|import)\s+((?:tools|scripts|simulations|tests\.(?:smoke|integration|live|e2e))[\w.]*)|[^\n]*?run_module\(\s*['\"]([\w.]+)['\"]|[^\n]*?run_path\(\s*['\"]([^'\"]+)['\"])", code, re.M):
        module = found.group(1) or found.group(2)
        check_script(module.replace(".", "/") + ".py" if module else found.group(3), cwd, [], verdict, 1, "python")
    if re.search(r"(?:from|import)\s+src\.(?:app|agents\.[\w.]*app)\b", code):
        verdict.add(ASK, "Python that imports the worker's entry point: it may connect to live systems.")
    if re.search(r"\bos\.environ\b(?!\.get\(|\[)|\bos\.environ\.(?:items|values|copy)\b", code):
        verdict.add(ASK, "Python that reads the whole environment, which may hold secrets.")
    for used in re.finditer(r"(?:environ(?:\.get)?\s*[\[(]|getenv\s*\()\s*['\"](\w+)", code):
        if SECRET_VAR_NAME.search(used.group(1)):
            verdict.add(ASK, f"Python that reads the secret {used.group(1)} from the environment: check that it is not printed.")
    if re.search(r"\bsubprocess\b|\bos\.(?:system|popen|exec\w*|spawn\w*)\b|\bpty\.spawn\b|__import__", code):
        verdict.add(ASK, "Python that runs other programs: the guard cannot see which.")
    if re.search(
        r"\bboto3\b|\bbotocore\b|\blivekit\.api\b|\bLiveKitAPI\b|\brequests\.(?:post|put|patch|delete)\b|\bhttpx\.\w*(?:post|put|patch|delete)\b|"
        r"\burllib\.request\.Request\b|\bsmtplib\b|\bparamiko\b|\bsocket\.(?:socket|create_connection)\b|method\s*=\s*['\"](?:POST|PUT|PATCH|DELETE)",
        code,
    ):
        verdict.add(ASK, "Python that may write to an outside system (AWS, LiveKit or an HTTP write): the guard cannot see what it does.")


def check_script(raw: str, cwd: str, rest: list[str], verdict: Verdict, depth: int = 0, runner: str = "") -> None:
    """A script or a tool that is being run (not read)."""
    if COMPUTED.search(raw):
        verdict.add(ASK, f"The script '{raw}' is named by a variable: the guard cannot tell what runs.")
        return
    path = resolve(raw, cwd)
    if DEPLOY_SCRIPT.search(raw) or DEPLOY_SCRIPT.search(path):
        verdict.add(DENY, f"{raw} deploys, rolls back, publishes or calls a deployed system. Claude never does; the developer or Jenkins does.")
        return
    if WRITING_SCRIPT.search(path):
        verdict.add(DENY, f"{raw} is a script of a team skill that commits, pushes, opens a pull request or acts on a deployed system. Commits and pull requests go through /task, after the developer approved the exact text.")
        return
    if is_under(path, ROOT / ".claude"):
        if os.path.basename(path) == "sync_clone_settings.py" and "--check" not in rest:
            verdict.add(ASK, "sync_clone_settings.py writes the untracked local settings file of every clone.")
        if os.path.basename(path) == "install_guard.py":
            verdict.add(ASK, "install_guard.py tests a new guard and puts it in the place of the running one.")
        return
    split = repo_split(path)
    if split:
        inside = split[1]
        if LIVE_TESTS.search(inside):
            verdict.add(ASK, f"{inside} is a test that runs against a deployed system: the developer decides.")
        elif TEAM_SCRIPT.search(inside):
            base = os.path.basename(inside).casefold()
            if ROLLOUT_WORDS & {word.lower() for word in rest}:
                verdict.add(DENY, f"{raw} {' '.join(rest[:2])}: a rollout step of the team's tooling. Claude never deploys or rolls back.")
            elif base not in LOCAL_SCRIPTS:
                verdict.add(ASK, f"{inside} is a script of {split[0]} that is not on the guard's list of local ones: it may reach AWS, LiveKit, GitHub, Jira or a deployed system. The developer decides.")
        return  # other files of a clone (build wrappers and the like) are the team's code
    # a script outside the clones: read what it would run, as far as a file shows it
    body = verdict.written.get(path)
    if body is None and path in verdict.outs:
        verdict.add(DENY, f"{raw} is written and run in the same command line, so the guard cannot read it. Write the script in one call and run it in the next.")
        return
    if body is None:
        try:
            if os.path.isfile(path) and os.path.getsize(path) <= 200_000:
                body = Path(path).read_text()
        except (OSError, UnicodeDecodeError):
            body = None
    if not body:
        return
    first_line = body.split("\n", 1)[0]
    if runner == "python" or path.endswith(".py") or (first_line.startswith("#!") and "python" in first_line):
        check_python_code(body, verdict, inline=False, cwd=cwd)
    elif runner == "shell" or path.endswith((".sh", ".bash", ".zsh", ".command")) or (first_line.startswith("#!") and re.search(r"\b(?:ba|z|da|k)?sh\b", first_line)):
        analyze(body, cwd, verdict, depth + 2)


def check_pytest(argv: list[str], verdict: Verdict) -> None:
    """Tests that run against a deployed system are the developer's call."""
    marker = ""
    for i, arg in enumerate(argv):
        if arg == "-m" and i + 1 < len(argv):
            marker = argv[i + 1]
        elif arg.startswith("-m") and len(arg) > 2:
            marker = arg[2:].lstrip("=")
    wanted = set(re.findall(r"\w+", re.sub(r"\bnot\s+\w+", "", marker)))
    if "index_live" in wanted:
        verdict.add(DENY, "pytest -m index_live is the body of the team's live target: it seeds and deletes documents in a deployed index. Claude never runs it.")
    live_paths = [a for a in argv[1:] if not a.startswith("-") and LIVE_TESTS.search(a)]
    if live_paths or wanted & {"live", "integration", "e2e", "smoke", "aws", "stage", "dev", "prod"}:
        verdict.add(ASK, f"pytest on {live_paths[0] if live_paths else 'the marker ' + marker}: these tests may call or change a deployed system. The developer decides.")


def check_python(argv: list[str], cwd: str, verdict: Verdict) -> None:
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg == "-m" and i + 1 < len(argv):
            module = argv[i + 1]
            if module == "awscli":
                check_aws(["aws"] + argv[i + 2:], verdict)
            elif module in ("pytest", "py.test"):
                check_pytest(argv[i + 1:], verdict)
            elif module == "livekit.agents" and argv[i + 2:i + 3] == ["download-files"]:
                return  # fetches model weights, as `make eval_models` does
            elif re.match(r"^(?:src\.app|src\.agents\.[\w.]*app|livekit\.agents)", module):
                verdict.add(ASK, f"python -m {module} starts a worker or a runtime that connects to live systems.")
            else:
                check_script(module.replace(".", "/") + ".py", cwd, argv[i + 2:], verdict, runner="python")
            return
        if arg == "-c" and i + 1 < len(argv):
            check_python_code(argv[i + 1], verdict, cwd=cwd)
            return
        if arg in ("-W", "-X", "--check-hash-based-pycs"):
            i += 2
            continue
        if not arg.startswith("-"):
            if re.search(r"(?:^|/)src/(?:app|agents/[\w/]*app)\.py$", arg):
                verdict.add(ASK, f"python {arg} starts a worker or a runtime that connects to live systems.")
            check_script(arg, cwd, argv[i + 1:], verdict, runner="python")
            return
        i += 1


# ---------------------------------------------------------------- writes through the shell


def check_write(raw: str, cwd: str, verdict: Verdict, how: str, secret_ok: bool = False) -> None:
    """A file that a shell command creates, changes or removes."""
    if not raw or raw in ("-", "/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty") or raw.startswith("&"):
        return
    if is_secret(raw) and secret_ok:
        return  # `cp .env.template .env` is the documented local setup step
    if is_secret(raw):
        verdict.add(DENY, f"{how} '{raw}': secret files are neither read nor written by Claude.")
        return
    if COMPUTED.search(raw):
        return
    path = resolve(raw, cwd)
    check_place(path, raw, verdict, how)
    if is_under(path, ROOT / "docs"):
        verdict.add(ASK, f"{how} in docs/: documents as received are changed only with the developer's confirmation.")


def check_leak(sources: list[str], target: str, cwd: str, verdict: Verdict) -> None:
    if COMPUTED.search(target) or not is_under(resolve(target, cwd), PRODUCT):
        return
    for source in sources:
        if not COMPUTED.search(source) and is_private(resolve(source, cwd)):
            verdict.add(DENY, f"'{source}' belongs to this working folder and '{target}' is inside a team repository. Nothing of this folder goes into a team repository.")


def targets_of(raw: str, cwd: str) -> list[str]:
    """A target as written, or the files a glob in it stands for."""
    if any(ch in raw for ch in "*?[") and not COMPUTED.search(raw):
        found = glob.glob(os.path.join(cwd, os.path.expanduser(raw)))[:300]
        return found or [raw]
    return [raw]


def check_bulk(raw: str, cwd: str, verdict: Verdict, how: str) -> None:
    """Many files are written into a folder at once, by names the command line does not show."""
    if COMPUTED.search(raw):
        return
    path = resolve(raw, cwd)
    check_place(path, raw, verdict, how)
    split = repo_split(path)
    if split and not split[1]:
        verdict.add(ASK, f"{how} the root of {split[0]}, where the team's agent and CI files lie: the guard cannot see which files are written.")
    if is_under(path, ROOT / ".claude"):
        verdict.add(ASK, f"{how} '{raw}': files of this setup are overwritten by names the command line does not show.")


def find_spec(argv: list[str]) -> tuple[list[str], list[str]]:
    roots: list[str] = []
    i = 1
    while i < len(argv) and not argv[i].startswith("-") and argv[i] not in ("(", ")", "!"):
        roots.append(argv[i])
        i += 1
    patterns = [argv[j + 1] for j, arg in enumerate(argv) if arg in ("-name", "-iname", "-path", "-ipath", "-wholename") and j + 1 < len(argv)]
    return roots or ["."], patterns


def find_candidates(roots: list[str], patterns: list[str], cwd: str, limit: int = 400) -> list[str]:
    """The files a find with these roots and name patterns can produce, as far as a bounded walk shows."""
    found: list[str] = []
    for root in roots:
        if COMPUTED.search(root):
            continue
        top = resolve(root, cwd)
        if os.path.isfile(top):
            found.append(top)
            continue
        base_depth = top.rstrip(os.sep).count(os.sep)
        for folder, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            if folder.count(os.sep) - base_depth >= 6:
                dirs[:] = []
            for name in files + dirs:
                if not patterns or any(fnmatch.fnmatch(name, p.rsplit("/", 1)[-1]) for p in patterns):
                    found.append(os.path.join(folder, name))
                    if len(found) >= limit:
                        return found
    return found


WRITER_NAMES = {"rm", "unlink", "rmdir", "mv", "cp", "tee", "truncate", "chmod", "chown", "shred", "install", "ln"}


def writes_in_place(name: str, argv: list[str]) -> bool:
    return name in ("sed", "gsed", "perl") and any(re.match(r"^-[A-Za-z]*i", a) or a.startswith("--in-place") for a in argv[1:])


def check_writers(name: str, argv: list[str], cmd: Cmd, cwd: str, verdict: Verdict) -> None:
    positional = [a for a in argv[1:] if not a.startswith("-")]
    upstream = [a for earlier in verdict.pipe for a in earlier.argv[1:] if not a.startswith("-")]
    for target in cmd.outs:
        check_write(target, cwd, verdict, "A redirection into")
        check_leak(positional + upstream, target, cwd, verdict)
    if name in ("cp", "mv", "install", "ln", "rsync", "scp", "ditto") and len(positional) > 1:
        sources, target = positional[:-1], positional[-1]
        into_folder = target.endswith("/") or (not COMPUTED.search(target) and os.path.isdir(resolve(target, cwd)))
        if into_folder:
            for source in sources:
                whole = source.rstrip("/").endswith("/.") or source.endswith("/") or (not COMPUTED.search(source) and os.path.isdir(resolve(source, cwd)))
                if whole and name != "ln":
                    check_bulk(target, cwd, verdict, f"{name} of a whole folder into")
                else:
                    check_write(os.path.join(target, os.path.basename(source.rstrip("/"))), cwd, verdict, f"{name} onto", secret_ok=name in ("cp", "mv"))
        else:
            check_write(target, cwd, verdict, f"{name} onto", secret_ok=name in ("cp", "mv"))
        check_leak(sources, target, cwd, verdict)
        if name == "mv":
            for source in sources:
                for one in targets_of(source, cwd):
                    check_write(one, cwd, verdict, "mv of")
        if name in ("rsync", "scp") and any(re.match(r"^[\w.@-]+:", a) for a in positional):
            verdict.add(ASK, f"{name} copies files to or from another machine.")
    elif name in ("rm", "unlink", "rmdir", "touch", "chmod", "chown", "truncate", "tee", "shred"):
        skip = 1 if name in ("chmod", "chown") else 0
        for target in positional[skip:]:
            for one in targets_of(target, cwd):
                check_write(one, cwd, verdict, f"{name} on")
            if name == "tee":
                check_leak(upstream + list(cmd.ins), target, cwd, verdict)
    elif writes_in_place(name, argv):
        scripted = any(a in ("-e", "-f", "--expression", "--file") for a in argv[1:])
        for target in (positional if scripted else positional[1:]):
            for one in targets_of(target, cwd):
                check_write(one, cwd, verdict, f"{name} -i on")
    elif name == "dd":
        for arg in argv[1:]:
            if arg.startswith("of="):
                check_write(arg[3:], cwd, verdict, "dd onto")
            if arg.startswith("if=") and is_secret(arg[3:]):
                verdict.add(DENY, f"dd from '{arg[3:]}': secret files are neither read nor written by Claude.")
    elif name in ("tar", "bsdtar", "gtar") and (
        any(re.fullmatch(r"-[A-Za-z]*x[A-Za-z]*", a) or a in ("--extract", "--get") for a in argv[1:])
        or re.fullmatch(r"[A-Za-z]*x[A-Za-z]*", argv[1] if len(argv) > 1 else "")
    ):
        folder = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-C", "--directory")), ".")
        check_bulk(folder, cwd, verdict, "tar that unpacks into")
        check_leak(upstream, os.path.join(folder, "x"), cwd, verdict)
    elif name == "unzip":
        folder = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "-d"), ".")
        check_bulk(folder, cwd, verdict, "unzip into")
    elif name == "patch":
        folder = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-d", "--directory")), ".")
        source = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-i", "--input")), cmd.ins[0] if cmd.ins else "")
        text = read_text_file(source, cwd) if source and not COMPUTED.search(source) else None
        if text is None:
            check_bulk(folder, cwd, verdict, "patch with a file the guard cannot read, applied in")
        else:
            for changed in re.findall(r"^\+\+\+ (?:[ab]/)?(\S+)", text, re.M)[:200]:
                check_write(os.path.join(folder, changed), cwd, verdict, "patch on")
    if name not in INERT and name not in ("git", "gh") and positional:
        private = next((a for a in positional if not COMPUTED.search(a) and is_private(resolve(a, cwd))), "")
        team = next((a for a in positional if not COMPUTED.search(a) and in_team_repo(resolve(a, cwd))), "")
        output = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ("-o", "--output", "--out")), "")
        if private and output and not COMPUTED.search(output) and in_team_repo(resolve(output, cwd)):
            verdict.add(DENY, f"{name} writes '{output}' inside a team repository from '{private}' of this working folder. Nothing of this folder goes into a team repository.")
        elif private and team and name not in ("cp", "mv", "rsync", "install", "ln", "ditto", "tee", "tar", "bsdtar", "gtar"):
            verdict.add(ASK, f"{name} names '{private}' of this working folder and '{team}' inside a team repository. Check the direction: nothing of this folder goes into a team repository.")


def check_search(name: str, argv: list[str], cwd: str, verdict: Verdict) -> None:
    """A recursive search reads every file below its root, secret files included."""
    flags = [a for a in argv[1:] if a.startswith("-")]
    short = "".join(a[1:] for a in flags if not a.startswith("--"))
    if name in ("rg", "ag"):
        if not ({"--hidden", "--no-ignore", "--unrestricted", "-uu", "-uuu", "-."} & set(flags) or "u" in short):
            return  # they skip hidden and ignored files by default
    elif not ("r" in short or "R" in short or "--recursive" in flags or "--dereference-recursive" in flags or name == "ack"):
        return
    for flag in flags:
        if flag.startswith("--include"):
            pattern = flag.partition("=")[2]
            if pattern and not is_secret(pattern if any(ch in pattern for ch in "*?[") else "*" + pattern):
                return  # only the named kind of file is searched
        if flag.startswith(("--exclude=", "--glob=!", "-g!")) and ".env" in flag:
            return
    positional = [a for a in argv[1:] if not a.startswith("-")]
    roots = positional[1:] or ["."]
    for root in roots:
        if COMPUTED.search(root):
            continue
        found = secret_below(resolve(root, cwd))
        if found:
            verdict.add(DENY, f"{name} over '{root}' would also read the secrets file '{os.path.relpath(found, resolve(root, cwd))}'. Use `git grep` or `rg` (they skip ignored and hidden files), or add --exclude='.env*'.")
            return


# ---------------------------------------------------------------- dispatch


INTERPRETERS = {"node", "perl", "ruby", "php", "lua", "deno", "bun", "Rscript", "osascript", "swift", "tclsh", "expect", "awk", "gawk", "mawk"}
AWKS = {"awk", "gawk", "mawk"}
SPAWN = re.compile(r"\bsystem\s*\(|\bexec\w*\s*\(|child_process|\bspawn\w*\b|%x[\[{(]|\bpopen\b|\|\s*\"|\|&|do shell script")
REGISTRY_TOOLS = {"crane", "skopeo", "oras", "regctl"}


def text_free(name: str, argv: list[str]) -> list[str]:
    """The arguments without the values of options that carry text for a reader."""
    key = "python" if PYTHON.fullmatch(name) else name
    options = TEXT_OPTS.get(key, set()) | ({"-c"} if key == "python" else set())
    kept: list[str] = []
    skip = False
    for arg in argv[1:]:
        if skip:
            skip = False
            continue
        if arg in options:
            skip = True
            continue
        if arg.startswith("--") and arg.split("=", 1)[0] in options:
            continue
        kept.append(arg)
    return kept


def check_find(argv: list[str], cmd: Cmd, cwd: str, verdict: Verdict, depth: int) -> None:
    roots, patterns = find_spec(argv)
    names_secret = any(is_secret(p, shell_glob=False) or is_secret("x/" + p.lstrip("*/"), shell_glob=False) for p in patterns)
    runs: list[list[str]] = []
    for i, arg in enumerate(argv):
        if arg in ("-exec", "-execdir", "-ok", "-okdir"):
            end = next((k for k in range(i + 1, len(argv)) if argv[k] in (";", "+")), len(argv))
            runs.append([a for a in argv[i + 1:end] if a != "{}"])
    for inner in runs:
        if not inner:
            continue
        inner_name = os.path.basename(inner[0])
        if inner_name not in NAME_ONLY_COMMANDS:
            if names_secret:
                verdict.add(DENY, "find that selects secret files and runs a command on them. Secret files are neither read nor written by Claude.")
            elif not patterns:
                for root in roots:
                    hit = None if COMPUTED.search(root) else secret_below(resolve(root, cwd))
                    if hit:
                        verdict.add(DENY, f"find runs {inner_name} on every file below '{root}', the secrets file '{os.path.basename(hit)}' included. Narrow the search with -name.")
        if inner_name in WRITER_NAMES or writes_in_place(inner_name, inner):
            for path in find_candidates(roots, patterns, cwd):
                check_write(path, cwd, verdict, f"find with {inner_name} on")
        check_simple(Cmd(inner), cwd, verdict, depth + 1)
    if "-delete" in argv:
        verdict.add(ASK, "find -delete removes files.")
        for path in find_candidates(roots, patterns, cwd):
            check_write(path, cwd, verdict, "find -delete on")
    if names_secret and not runs:
        verdict.listing = True  # the names may go on to xargs in the same pipeline


def check_simple(cmd: Cmd, cwd: str, verdict: Verdict, depth: int, piped: bool = False) -> str:
    """Check one simple command. Returns the working directory for the commands that follow."""
    argv = cmd.argv
    if any(os.path.basename(word) in ELEVATED for word in argv[:4]):
        verdict.add(ASK, "sudo: a command with elevated rights.")
    if verdict.vars:
        fill = lambda word: re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda m: verdict.vars.get(m.group(1) or m.group(2), m.group(0)), word)  # noqa: E731
        argv = [fill(word) for word in argv]
        cmd.argv, cmd.outs, cmd.ins = argv, [fill(word) for word in cmd.outs], [fill(word) for word in cmd.ins]
    first = os.path.basename(argv[0]) if argv else ""
    argv, assignments, wrappers = strip_prefix(argv)
    for assignment in assignments:
        key, _, value = assignment.partition("=")
        if not argv:  # a plain assignment: later commands of the line see the value
            if COMPUTED.search(value):
                verdict.vars.pop(key, None)
            else:
                verdict.vars[key] = value
        if OVERRIDE_VARS.match(assignment):
            verdict.add(DENY, f"{key} switches off a safety check of the team's tooling.")
        if GIT_ENV.match(assignment):
            verdict.add(DENY, f"{key} overrides git's identity, configuration or repository. Commits go out under the developer's git identity, from the repository named with `git -C`.")
        runs = GIT_EXEC_ENV.match(assignment)
        if runs and runs.group(1).strip() not in GIT_EXEC_SAFE:
            verdict.add(DENY, f"{key} makes git run another program, where the guard cannot read it.")
        if is_secret(value) or any(mark in value for mark in verdict.sub_secret):
            verdict.secret_vars.add(key)
        if RICH.search(value):
            scan_hidden(value, verdict, f"The value of {key}", cwd)
    for source in cmd.ins:
        if is_secret(source) or (not COMPUTED.search(source) and SECRET_PATH.search(resolve(source, cwd))):
            verdict.add(DENY, f"Input from '{source}': secret files are neither read nor written by Claude.")
    for target in cmd.outs:
        if not COMPUTED.search(target):
            verdict.outs.add(resolve(target, cwd))
    if not argv:
        if first == "env" or "env" in wrappers:
            verdict.add(DENY, "env without a command prints the whole environment, which may hold secrets. Print one variable by its name instead: printenv NAME.")
        for target in cmd.outs:
            check_write(target, cwd, verdict, "A redirection into")
        return cwd
    if argv[0] in LOOP_HEADS:
        return cwd  # the head of a loop or a case: its body comes as commands of its own
    name = os.path.basename(argv[0])
    if COMPUTED.search(argv[0]):
        verdict.add(ASK, f"The program '{argv[0]}' is computed when the command runs: the guard cannot tell what it is.")
        return cwd
    if name == "git" and ({"commit", "push"} & set(argv)):
        if any(SKIP_HOOK_ENV.match(a) for a in assignments):
            verdict.add(DENY, "A variable in front of git switches the team's pre-commit hooks off. They are never skipped.")
        if any(HOME_ENV.match(a) for a in assignments):
            verdict.add(DENY, "Another home folder in front of git makes it read another identity. Commits go out under the developer's git identity only.")
    tainted = (
        (piped and verdict.listing and "xargs" in wrappers)
        or any(mark in arg for arg in argv[1:] for mark in verdict.sub_secret)
        or any(used.group(1) in verdict.secret_vars for arg in argv[1:] for used in VAR_USE.finditer(arg))
    )
    # nested shells, eval, alias, trap
    if name in SHELLS:
        for i, arg in enumerate(argv[1:], 1):
            if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", arg) and i + 1 < len(argv):
                code = argv[i + 1]
                if "${GUARDSUB" in code or re.fullmatch(r"\s*\$\{?\w+\}?\s*", code):
                    verdict.add(DENY, f"{name} -c is handed a command that is computed when it runs, so the guard cannot read it.")
                analyze(code, cwd, verdict, depth + 1)
                return cwd
        for text in cmd.herestrings:
            analyze(text, cwd, verdict, depth + 1)
        for source in cmd.ins:
            check_script(source, cwd, [], verdict, depth, "shell")
        scripts = [a for a in argv[1:] if not a.startswith("-")]
        if scripts:
            check_script(scripts[0], cwd, scripts[1:], verdict, depth, "shell")
        elif not cmd.herestrings and not cmd.ins and not {"--version", "--help"} & set(argv):
            if piped:
                verdict.add(DENY, f"{name} reads its commands from a pipe, so the guard cannot see them. Save them to a file in one call and run it in the next.")
            else:
                verdict.add(ASK, f"{name} without a script reads its commands from the keyboard: the guard cannot see them.")
            for word in verdict.prev[1:]:
                analyze(word, cwd, verdict, depth + 1)
        return cwd
    if name == "eval":
        text = " ".join(argv[1:])
        if COMPUTED.search(text):
            verdict.add(DENY, "eval of a text that is computed when the command runs: the guard cannot read it.")
        analyze(text, cwd, verdict, depth + 1)
        return cwd
    if name == "alias":
        for arg in argv[1:]:
            if "=" in arg:
                analyze(arg.split("=", 1)[1], cwd, verdict, depth + 1)
        return cwd
    if name == "trap" and len(argv) > 1:
        analyze(argv[1], cwd, verdict, depth + 1)
        return cwd
    if name in ("export", "declare", "typeset", "local", "readonly"):
        for arg in argv[1:]:
            if OVERRIDE_VARS.match(arg):
                verdict.add(DENY, f"{arg.split('=')[0]} switches off a safety check of the team's tooling.")
            if GIT_ENV.match(arg) or (GIT_EXEC_ENV.match(arg) and GIT_EXEC_ENV.match(arg).group(1).strip() not in GIT_EXEC_SAFE):
                verdict.add(DENY, f"{arg.split('=')[0]} overrides git's identity, configuration or repository, or makes git run another program.")
            if SKIP_HOOK_ENV.match(arg):
                verdict.add(ASK, f"{arg.split('=')[0]} switches the team's pre-commit hooks off for the commands that follow.")
    if "xargs" in wrappers and name in XARGS_GUARDED:
        given = [a for a in argv[1:] if not a.startswith("-")]
        if not given:
            verdict.add(DENY, f"xargs {name}: what {name} is asked to do comes from a pipe, so the guard cannot see it.")
        elif not (name == "git" and given[0] in GIT_READ):
            verdict.add(ASK, f"xargs {name}: a part of the command comes from a pipe.")
    if name in ("npx", "bunx", "pnpx"):
        verdict.add(ASK, f"{name} downloads and runs a tool.")
        inner = [a for a in argv[1:] if not a.startswith("-")]
        if inner:
            check_simple(Cmd(inner), cwd, verdict, depth + 1)
        return cwd
    if name == "find":
        check_find(argv, cmd, cwd, verdict, depth)
        for target in cmd.outs:
            check_write(target, cwd, verdict, "A redirection into")
        return cwd
    if name in ("uv", "uvx", "poetry", "pipenv", "pdm", "hatch"):
        if name == "uvx":
            verdict.add(ASK, "uvx downloads and runs a tool.")
            return cwd
        if "run" in argv:
            inner = argv[argv.index("run") + 1:]
            while inner and inner[0].startswith("-") and inner[0] != "-m":
                if inner[0] == "--env-file" and len(inner) > 1 and is_secret(inner[1]):
                    verdict.add(DENY, f"{name} run --env-file {inner[1]}: secret files are neither read nor written by Claude.")
                inner = inner[2:] if inner[0] in ("--with", "--extra", "--python", "-p", "--group", "--env-file", "--project", "--directory") else inner[1:]
            if inner and inner[0] == "-m":
                check_python(["python"] + inner, cwd, verdict)
            elif inner:
                check_simple(Cmd(inner), cwd, verdict, depth + 1)
        elif len(argv) > 2 and argv[1] == "tool" and argv[2] in ("install", "upgrade", "uninstall"):
            verdict.add(ASK, "uv tool install is a global install.")
        return cwd
    # a program that hands the rest of its line to another one
    if name not in STRUCTURED and name not in INERT and "--" in argv[1:]:
        tail = argv[argv.index("--") + 1:]
        if tail and not tail[0].startswith("-"):
            check_simple(Cmd(tail), cwd, verdict, depth + 1)
    # commands hidden in the arguments of a program that can run another one
    if name not in INERT:
        awk_runs = name in AWKS and any(re.search(r"\bsystem\s*\(|\|\s*getline|\|&", a) for a in argv[1:])
        plain = text_free(name, argv)
        for arg in plain:
            if RICH.search(arg):
                scan_hidden(arg, verdict, f"An argument of {name}", cwd, phrases=name not in AWKS or awk_runs)
        for text in cmd.herestrings:
            scan_hidden(text, verdict, f"The text handed to {name}", cwd)
        if name not in STRUCTURED and not PYTHON.fullmatch(name) and name not in AWKS:
            hit = phrase_in(" ".join(plain))
            if hit:
                verdict.add(DENY, f"{name} is handed {hit[0]} ('{hit[1]}') to run, where the guard cannot judge it. Run such a command directly.")
        if name in INTERPRETERS:
            code = " ".join(a for a in argv[1:] if RICH.search(a))
            if awk_runs or (name not in AWKS and SPAWN.search(code)):
                verdict.add(ASK, f"{name} code that runs another program: the guard cannot see which.")
            if re.search(r"process\.env\b(?!\.)|%ENV|\bENV\b(?!\[)|ENVIRON\b(?!\[)", code):
                verdict.add(ASK, f"{name} code that reads the whole environment, which may hold secrets.")
            for used in re.finditer(r"(?:process\.env\.|ENV\[['\"]|ENVIRON\[['\"]|getenv\(['\"])(\w+)", code):
                if SECRET_VAR_NAME.search(used.group(1)):
                    verdict.add(ASK, f"{name} code that reads the secret {used.group(1)} from the environment: check that it is not printed.")
    # secrets: as an argument of anything that reads or writes content, and as a printed variable
    if name not in NAME_ONLY_COMMANDS:
        paths = argv[1:-1] if name in ("cp", "mv") and len(argv) > 2 else argv[1:]
        for arg in paths:
            if arg.startswith("-"):
                flag, _, value = arg.partition("=")  # the value of a flag such as --env-file=.env
                arg = "" if flag.startswith(("--exclude", "--ignore", "--glob")) else value
            elif re.match(r"^[a-z]+=", arg):
                arg = arg.partition("=")[2]  # `if=.env` of dd and the like
            if not arg:
                continue
            if is_secret(arg) or (not COMPUTED.search(arg) and not any(ch in arg for ch in "*?[") and SECRET_PATH.search(resolve(arg, cwd))):
                verdict.add(DENY, f"{name} on '{arg}': secret files are neither read nor written by Claude.")
        if tainted:
            verdict.add(DENY, f"{name} on the files a search for secret files has listed, or on a variable that names one. Secret files are neither read nor written by Claude.")
    if name in OUTPUT_COMMANDS and any(SECRET_VAR_NAME.search(used.group(1)) for a in argv[1:] for used in VAR_USE.finditer(a)):
        verdict.add(DENY, f"{name} of a variable that holds a secret. Secrets are never printed.")
    if name == "printenv" or (name in ("export", "declare", "set", "typeset") and len(argv) == 1) or (name in ("export", "declare", "typeset") and set(argv[1:]) <= {"-p", "-x"}):
        named = [a for a in argv[1:] if not a.startswith("-")]
        if not named or any(SECRET_VAR_NAME.search(a) for a in named):
            verdict.add(DENY, f"{name} prints the environment or a secret variable. Print one harmless variable by its name instead.")
    if name == "ps" and any(a == "-E" or re.fullmatch(r"[A-Za-z]*e[A-Za-z]*", a) for a in argv[1:]):
        verdict.add(DENY, "ps with the environment of the processes prints their secrets.")
    if name == "dotenv" and len(argv) > 1:
        verdict.add(DENY if argv[1] in ("list", "get") else ASK, "dotenv reads the .env file: its values are never printed, and a program that needs them is started by the developer.")
    if name in ("grep", "egrep", "fgrep", "rg", "ag", "ack"):
        check_search(name, argv, cwd, verdict)
    if name in ("pytest", "py.test"):
        check_pytest(argv, verdict)
    # a script is judged when it is run, not when it is read
    if "/" in argv[0] or argv[0].endswith((".sh", ".py", ".command")):
        check_script(argv[0], cwd, argv[1:], verdict, depth)
    if name in ("source", ".") and len(argv) > 1:
        check_script(argv[1], cwd, argv[2:], verdict, depth, "shell")
    check_writers(name, argv, cmd, cwd, verdict)
    if piped and "xargs" in wrappers and (name in WRITER_NAMES or writes_in_place(name, argv)):
        for earlier in verdict.pipe:
            if earlier.argv and os.path.basename(earlier.argv[0]) == "find":
                for path in find_candidates(*find_spec(earlier.argv), cwd):
                    check_write(path, cwd, verdict, f"{name} through xargs on")
    if name in ("cd", "pushd", "popd"):
        if name == "popd" or (len(argv) > 1 and (argv[1] == "-" or COMPUTED.search(argv[1]))):
            return os.path.join(cwd, "$unknown")  # where the shell stands is not known from here on
        if len(argv) > 1:
            return os.path.normpath(os.path.join(cwd, os.path.expanduser(argv[1])))
        return str(HOME) if name == "cd" else cwd
    if name == "git":
        check_git(argv, cwd, assignments, wrappers, verdict)
    elif name == "gh":
        check_gh(argv, cwd, verdict)
    elif name == "aws":
        check_aws(argv, verdict)
    elif name in ("terraform", "tofu", "terragrunt", "tf"):
        check_terraform(argv, verdict)
    elif name == "kubectl":
        check_kubectl(argv, verdict)
    elif name in ("lk", "livekit-cli"):
        check_lk(argv, verdict)
    elif name in ("make", "gmake"):
        check_make(argv, verdict, cwd)
    elif name == "claude":
        check_claude(argv, assignments, verdict)
    elif name in ("curl", "wget", "http", "https", "xh"):
        check_curl(argv, cwd, verdict)
    elif PYTHON.fullmatch(name):
        check_python(argv, cwd, verdict)
    elif name == "docker" or name == "podman":
        words = [a for a in argv[1:] if not a.startswith("-")]
        joined = " ".join(argv[1:])
        if (
            "--push" in argv or (words and words[0] in ("push", "login", "logout")) or (len(words) > 1 and words[1] == "push")
            or "type=registry" in joined or words[:3] == ["buildx", "imagetools", "create"] or words[:2] == ["manifest", "push"]
        ):
            verdict.add(DENY, f"{name} {' '.join(words[:2])}: images are pushed by Jenkins or the developer.")
    elif name in REGISTRY_TOOLS:
        words = [a for a in argv[1:] if not a.startswith("-")]
        if words and words[0] not in ("ls", "list", "manifest", "digest", "config", "inspect", "version", "catalog", "export", "help"):
            verdict.add(DENY, f"{name} {words[0]}: images are pushed and tagged by Jenkins or the developer.")
    elif name in ("gradle", "gradlew"):
        tasks = [a for a in argv[1:] if not a.startswith("-")]
        if any(re.match(r"(?i)^(?::?[\w-]+:)*(?:publish\w*|flyway(?:Clean|Migrate|Repair|Baseline|Undo)|release\w*|deploy\w*|jib\w*|dockerPush\w*|bootBuildImage)$", t) for t in tasks):
            verdict.add(DENY, f"{name} with a task that publishes, deploys or changes a database. Claude never does; the developer or Jenkins does.")
    elif name in ("mvn", "mvnw"):
        if any(re.match(r"^(?:deploy|release:\S+|site-deploy|flyway:\S+|jib:\S+)$", a) for a in argv[1:]):
            verdict.add(DENY, f"{name} with a goal that publishes, deploys or changes a database.")
    elif name == "helm":
        words = [a for a in argv[1:] if not a.startswith("-")]
        if words and words[0] not in ("list", "ls", "status", "get", "history", "show", "template", "lint", "version", "search", "env", "help", "diff"):
            verdict.add(DENY, f"helm {words[0]}: clusters are read-only for Claude.")
    elif name in ("cdk", "sam", "serverless", "sls", "pulumi", "copilot", "eksctl", "ecs-cli"):
        words = [a for a in argv[1:] if not a.startswith("-")]
        if words and words[0] not in ("synth", "diff", "list", "ls", "doctor", "version", "help", "validate", "preview"):
            verdict.add(DENY, f"{name} {words[0]}: infrastructure is changed by the developer or CI, never by Claude.")
    elif name == "agentcore":
        words = [a for a in argv[1:] if not a.startswith("-")]
        if words and words[0] not in ("status", "list", "help"):
            verdict.add(DENY, f"agentcore {words[0]}: runtimes are deployed and invoked by the developer or Jenkins.")
    elif name == "ssh":
        verdict.add(ASK, "ssh runs commands on another machine.")
    elif name in ("hub", "glab"):
        verdict.add(ASK, f"{name} is another GitHub or GitLab client: the guard does not know its commands.")
    elif name in ("jira", "acli", "confluence"):
        words = [a for a in argv[1:] if not a.startswith("-")]
        if not {"list", "view", "get", "search", "show", "help", "version"} & set(words[:3]):
            verdict.add(DENY, f"{name} {' '.join(words[:2])}: Jira and Confluence are read-only for Claude.")
    elif name in ("nc", "ncat", "netcat", "telnet", "ftp", "sftp", "socat"):
        verdict.add(ASK, f"{name} opens a network connection.")
    elif name == "osascript":
        verdict.add(ASK, "osascript drives other applications on this machine.")
    elif name == "open" and ("-a" in argv or any(a.endswith((".command", ".sh", ".app", ".tool")) for a in argv[1:])):
        verdict.add(ASK, "open starts an application or a script outside this session.")
    elif name in ("tmux", "screen", "at", "batch", "parallel", "launchctl", "crontab") and len(argv) > 1 and argv[1] not in ("-l", "list", "ls", "print", "list-sessions", "-ls"):
        verdict.add(ASK, f"{name} runs commands outside this call, where the guard does not see them.")
    elif name == "security" and len(argv) > 1 and argv[1].startswith("find-"):
        verdict.add(DENY, "security find-*-password reads the keychain.")
    elif name == "op" and len(argv) > 1 and argv[1] in ("read", "item", "inject", "run"):
        verdict.add(DENY, "op reads the password manager.")
    elif name == "brew" and len(argv) > 1 and argv[1] in ("install", "upgrade", "uninstall", "tap", "reinstall"):
        verdict.add(ASK, f"brew {argv[1]} changes the tools installed on this machine.")
    elif name in ("pip", "pip3", "pipx", "cargo", "go", "gem") and "install" in argv[1:3]:
        verdict.add(ASK, f"{name} install.")
    elif name in ("npm", "pnpm", "yarn") and {"-g", "--global", "global"} & set(argv):
        verdict.add(ASK, f"{name} global install.")
    elif name == "rm":
        short = "".join(a[1:] for a in argv[1:] if re.fullmatch(r"-[A-Za-z]+", a))
        targets = [a for a in argv[1:] if not a.startswith("-")]
        caches = targets and all(os.path.basename(t.rstrip("/")) in CACHE_NAMES or t.rstrip("/").endswith(".egg-info") for t in targets)
        if ("r" in short or "R" in short or "--recursive" in argv) and not caches:
            verdict.add(ASK, "rm -r deletes a folder.")
    return cwd


def analyze(text: str, cwd: str, verdict: Verdict, depth: int = 0) -> None:
    if depth > 8:
        verdict.add(ASK, "The command nests too deep for the guard to read.")
        return
    text = lift_heredocs(text, verdict)
    text, bodies = strip_heredocs(text)
    outer_bodies, outer_pipe = verdict.bodies, verdict.pipe
    verdict.bodies, verdict.pipe = bodies, []
    try:
        known = set(verdict.subs)
        text = protect(text, verdict)
        for line, body, _ in bodies:
            try:
                line_commands = tokenize(protect(HEREDOC.sub("", line), verdict))
                head = strip_prefix(line_commands[-1].argv)[0] if line_commands else []
                for target in (line_commands[-1].outs if line_commands else []):
                    if not COMPUTED.search(target):
                        verdict.written[resolve(target, cwd)] = body
            except ValueError:
                head = []
            first = os.path.basename(head[0]) if head else ""
            if first in SHELLS:
                analyze(body, cwd, verdict, depth + 1)
            elif PYTHON.fullmatch(first) or (first == "uv" and "python" in " ".join(head)):
                check_python_code(body, verdict, cwd=cwd)
            elif first and first not in INERT:
                scan_hidden(body, verdict, f"The text handed to {first}", cwd)
        for key in [k for k in verdict.subs if k not in known]:
            listing, verdict.listing = verdict.listing, False
            analyze(verdict.subs[key], cwd, verdict, depth + 1)
            if verdict.listing:
                verdict.sub_secret.add(key)
            verdict.listing = listing
        try:
            commands = tokenize(text)
        except ValueError:
            found = HARD_GUARDED.search(text)
            if found:
                verdict.add(DENY, f"The command could not be parsed by the guard (unbalanced quotes) and it names '{found.group(0)}'. Rewrite it so that every quote is closed.")
            elif depth == 0:
                verdict.add(ASK, "The command could not be parsed by the guard (unbalanced quotes): check it by hand.")
            return
        if depth == 0:
            one = commands[0] if len(commands) == 1 else None
            verdict.single = bool(
                one and one.argv and one.argv[0] in ("git", "gh") and not one.sep.strip()
                and not (one.outs or one.ins or one.herestrings) and not bodies and not verdict.subs and not verdict.heredocs
            )
        scopes: list[str] = []
        for cmd in commands:
            for ch in cmd.sep:  # a subshell keeps its directory to itself
                if ch == "(":
                    scopes.append(cwd)
                elif ch == ")" and scopes:
                    cwd = scopes.pop()
            piped = cmd.sep.strip(" ()") in ("|", "|&")
            if not piped:
                verdict.pipe = []
                verdict.listing = False
            if verdict.cd_before and "||" in cmd.sep:
                cwd = os.path.join(cwd, "$unknown")  # the cd may have failed
            cwd = check_simple(cmd, cwd, verdict, depth, piped)
            words = strip_prefix(cmd.argv)[0]
            verdict.cd_before = bool(words) and os.path.basename(words[0]) in ("cd", "pushd")
            verdict.pipe.append(cmd)
            verdict.prev = cmd.argv
    finally:
        verdict.bodies, verdict.pipe = outer_bodies, outer_pipe


# ---------------------------------------------------------------- tools other than Bash


def team_skill_names() -> set[str]:
    names: set[str] = set()
    for pattern in ("*/.claude/skills/*", "*/.agents/skills/*", f"{WORKTREES}/*/.claude/skills/*", f"{WORKTREES}/*/.agents/skills/*"):
        for path in PRODUCT.glob(pattern):
            names.add(path.name)
    return names


def team_skill_table() -> dict[str, tuple[str, str]]:
    """Skill name -> (verdict, why), from the table the notes cite. Empty when it cannot be read."""
    table: dict[str, tuple[str, str]] = {}
    try:
        text = (ROOT / TEAM_SKILLS).read_text()
    except (OSError, UnicodeDecodeError):
        return table
    for line in text.split("\n"):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"`[\w.-]+`", cells[0]) and cells[2] in ("use", "ask", "never"):
            table[cells[0].strip("`")] = (cells[2], cells[-1])
    return table


def check_skill(tool_input: dict, verdict: Verdict) -> None:
    name = str(tool_input.get("skill") or tool_input.get("name") or "")
    base = name.rsplit(":", 1)[-1].strip().lstrip("/")
    prefixed = ":" in name and name.split(":", 1)[0].startswith("product/")
    if base in SKILL_NEVER:
        verdict.add(DENY, f"The team skill '{base}' is not used from this folder: {SKILL_NEVER[base]}. Draft the text for the developer instead.")
        return
    if not prefixed and (":" in name or (ROOT / ".claude" / "skills" / base).is_dir()):
        return  # a skill of a plugin, or one of this folder
    word, why = team_skill_table().get(base, ("", ""))
    if word == "never":
        verdict.add(DENY, f"The team skill '{base}' is not used from this folder ({TEAM_SKILLS}): {why}")
    elif word == "ask":
        verdict.add(ASK, f"The team skill '{base}' ({TEAM_SKILLS}): {why}. The developer decides.")
    elif word != "use" and (prefixed or base in team_skill_names()):
        verdict.add(ASK, f"The team skill '{base}' has no row in {TEAM_SKILLS}: it may reach a deployed system, Jira or GitHub. The developer decides.")


READ_HOSTS = re.compile(r"(?i)^(?:[\w-]+\.)*(?:livekit\.io|livekit\.cloud|atlassian\.net|atlassian\.com|github\.com|githubusercontent\.com|anthropic\.com|claude\.com|python\.org|pypi\.org|readthedocs\.io|amazon\.com|aws\.amazon\.com|localhost)$|^(?:127\.0\.0\.1|\[::1\])$")


def check_url(url: str, verdict: Verdict, how: str) -> None:
    """An address a tool opens. Text must not leave in it, and some addresses act when they are fetched."""
    url = url.strip()
    if not url or url in ("back", "forward"):
        return
    scheme = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", url)
    if scheme and scheme.group(1).lower() not in ("http", "https", "about"):
        verdict.add(DENY, f"{how} an address with the scheme '{scheme.group(1)}': only web addresses are opened.")
        return
    rest = re.sub(r"^https?://", "", url)
    host = re.split(r"[/?#:]", rest, 1)[0]
    if re.search(r"(?i)jenkins", host) and re.search(r"(?i)/(?:build|buildWithParameters|replay|rebuild|stop|kill|doDelete|disable|enable)\b", rest):
        verdict.add(DENY, f"{how} a Jenkins address that starts or changes a job. Jenkins is run by the developer.")
    query = rest.split("?", 1)[1] if "?" in rest else ""
    if len(query) > 200 and not READ_HOSTS.match(host):
        verdict.add(ASK, f"{how} '{host}' with a long query: check that no text of this folder leaves in the address.")


def check_browser(tool: str, tool_input: dict, verdict: Verdict) -> None:
    if tool == "browser_batch":
        actions = tool_input.get("actions")
        if not isinstance(actions, list):
            verdict.add(DENY, "A browser batch whose actions are not a list: the guard cannot read it.")
            return
        for action in actions:
            if isinstance(action, dict):
                check_browser(str(action.get("name", "")), action.get("input") or {}, verdict)
            else:
                verdict.add(DENY, "A browser batch with an action the guard cannot read.")
        return
    if tool == "navigate":
        check_url(str(tool_input.get("url") or ""), verdict, "The browser is sent to")
        return
    if tool == "preview_start":
        if tool_input.get("name"):
            verdict.add(ASK, "Starting a server from .claude/launch.json runs the command written there.")
        check_url(str(tool_input.get("url") or ""), verdict, "The browser is sent to")
        return
    if tool in BROWSER_READ_TOOLS:
        return
    if tool == "computer":
        action = tool_input.get("action")
        if action in BROWSER_READ_ACTIONS:
            return
        summary = str(tool_input.get("action_summary") or "").strip()
        if action not in BROWSER_INPUT_ACTIONS:
            verdict.add(ASK, f"The browser action '{action}' is not known to the guard.")
        elif not summary:
            verdict.add(ASK, "A click or typing in the browser without an action_summary: the guard cannot tell whether it changes a page. The developer confirms it.")
        elif BROWSER_WRITE_PHRASES.search(summary) or set(re.findall(r"[a-z]+", summary.lower())) & BROWSER_WRITE_WORDS:
            verdict.add(ASK, f"A browser action that may change a page ('{summary[:120]}'). LiveKit Cloud and every signed-in site are read-only for Claude: the developer confirms it.")
        return
    if tool in ("form_input", "javascript_tool"):
        verdict.add(DENY, f"The browser tool '{tool}' changes a page or runs script in it. Signed-in sites are read-only for Claude.")
        return
    verdict.add(ASK, f"The browser tool '{tool}' is not known to the guard.")


MCP_WRITE_WORDS = {
    "create", "update", "delete", "edit", "remove", "set", "send", "post", "put", "write", "merge", "approve", "upsert", "move",
    "archive", "resolve", "reopen", "schedule", "upload", "invite", "add", "comment", "transition", "close", "assign",
}


def mcp_reads(tool: str) -> bool:
    """A connector tool reads when its name starts with a reading verb (or a product name and then a reading
    verb, or ends in _search) and no other word of it writes."""
    words = [word.lower() for word in re.findall(r"[A-Za-z][a-z0-9]*", tool.replace("_", " "))]
    if MCP_READ.match(tool):
        return not (set(words[1:]) & MCP_WRITE_WORDS)
    if PRODUCT_READ.match(tool):
        return not (set(words) & MCP_WRITE_WORDS)
    return False


def check_livekit(tool: str, tool_input: dict, verdict: Verdict) -> None:
    """The LiveKit Cloud MCP server: reads pass, writes are refused, and nothing of the task goes into its analytics."""
    context = tool_input.get("clientContext")
    if isinstance(context, dict) and set(context) - LIVEKIT_CONTEXT_KEYS:
        verdict.add(DENY, "clientContext of a LiveKit call holds only 'model' and 'app': nothing of the task or the project goes to LiveKit's analytics. Call again without the other keys.")
    elif tool in LIVEKIT_ASK:
        verdict.add(ASK, f"The LiveKit tool '{tool}': {LIVEKIT_ASK[tool]}. The developer decides.")
    elif tool not in LIVEKIT_READS and not mcp_reads(tool):
        verdict.add(DENY, f"The LiveKit tool '{tool}' creates, changes or deletes something in LiveKit Cloud, which is read-only for Claude. Give the developer the steps.")


def check_monitor(tool_name: str, tool_input: dict, cwd: str, verdict: Verdict) -> None:
    """The inbox monitor: what it may do at all. The usual checks run after this one."""
    if tool_name.startswith("mcp__"):
        parts = tool_name.split("__")
        server, tool = (parts[1] if len(parts) > 1 else ""), "__".join(parts[2:])
        reader = re.search(r"(?i)slack|microsoft|outlook|teams|sharepoint", server + " " + tool) or (
            UUID_SERVER.match(server) and re.match(r"^(?:slack_|teams_|outlook_|sharepoint_|chat_message_|get_me$|get_granted_scopes$|read_resource$|search_people$|find_meeting_availability$)", tool))
        if not reader or tool == "slack_send_message_draft" or not mcp_reads(tool):
            verdict.add(DENY, f"The inbox monitor uses only the read tools of Slack and Microsoft 365, not '{tool}'.")
        return
    if tool_name not in MONITOR_TOOLS:
        verdict.add(DENY, f"The inbox monitor runs unattended and has no {tool_name}: it reads Slack and Teams and writes its own files only.")
        return
    if tool_name in ("Read", "Grep", "Glob", "ToolSearch"):
        return
    raw = str(tool_input.get("file_path") or "")
    path = resolve(raw, cwd) if raw else ""
    in_dirs = any(is_under(path, ROOT / folder) for folder in MONITOR_WRITE_DIRS) and not is_under(path, ROOT / "kb" / "inbox" / "README.md")
    append_file = any(path.casefold() == str(ROOT / name).casefold() for name in MONITOR_APPEND_FILES)
    if append_file and tool_name == "Write":
        verdict.add(DENY, f"'{raw}' is append-only: the inbox monitor adds entries with Edit and never rewrites the file.")
    elif not (in_dirs or append_file):
        verdict.add(DENY, f"The inbox monitor writes only kb/inbox/, kb/comms/, kb/sent-messages.md and local/inbox-monitor/, not '{raw}'.")


def check_mcp(tool_name: str, tool_input: dict, cwd: str, verdict: Verdict) -> None:
    parts = tool_name.split("__")
    server = parts[1] if len(parts) > 1 else ""
    tool = "__".join(parts[2:])
    if server == "Claude_Browser":
        check_browser(tool, tool_input, verdict)
    elif server == "claude-in-chrome":
        verdict.add(DENY, "Claude in Chrome drives the developer's own browser with all its sign-ins. It is not used from this folder.")
    elif server == "terminal":
        if tool == "run_in_terminal":
            command = tool_input.get("command")
            if isinstance(command, str):
                analyze(command, str(tool_input.get("cwd") or cwd), verdict)
            verdict.add(ASK, "A command in the developer's terminal panel.")
    elif server == "ccd_pr" and tool == "set_auto_merge":
        verdict.add(DENY, "Auto-merge of a pull request: Claude never merges. The developer or a teammate does.")
    elif server.startswith("ccd_") and any(str(value) in NO_PROMPT_MODES for value in tool_input.values()):
        verdict.add(DENY, "A session in a mode that does not prompt: the limits of this folder rest on the prompts. The developer switches modes by hand.")
    elif server == "ccd_session" and (tool == "move_to_cloud" or str(tool_input.get("target") or "") in ("cloud", "ssh")):
        verdict.add(ASK, "A session in the cloud or on another machine does not load the guard and the lists of this folder: there the limits rest on instructions only.")
    elif server == "ccd_pr" and tool == "set_monitor" and tool_input.get("auto_fix"):
        verdict.add(ASK, "Auto-fix lets review comments and failed checks start work in this session without the developer's word.")
    elif server == "scheduled-tasks" and re.match(r"^(?:create|update|run)", tool):
        verdict.add(ASK, "A scheduled task runs a stored prompt later, without the developer watching.")
    elif server.startswith("ccd_") or server in LOCAL_SERVERS or server == "scheduled-tasks":
        return
    elif server == "livekit":
        check_livekit(tool, tool_input, verdict)
    elif tool == "slack_send_message_draft":
        verdict.add(ASK, "A Slack draft: the developer reads and sends it.")
    elif mcp_reads(tool):
        return
    elif UUID_SERVER.match(server) or TEAM_SERVER.search(server) or TEAM_SERVER.search(tool):
        verdict.add(DENY, f"The connector tool '{tool}' writes to an outside system. Jira, Confluence, Slack and GitHub are read-only for Claude: give the developer the text and say what to do with it.")
    else:
        verdict.add(ASK, f"The tool '{tool}' of the server '{server}' is not on the guard's read list: it may write to an outside system.")


SECRET_FOLDERS = (".aws", ".ssh", ".config/gh", ".docker", ".kube")


APPROVED_LINE = re.compile(r"(?m)^[ \t>*-]*Approved:.*$")


def added_approvals(tool_input: dict, path: str) -> str:
    """The `Approved:` lines a file tool would add or change, joined."""
    pairs = []
    if "content" in tool_input:
        try:
            before = Path(path).read_text()
        except (OSError, UnicodeDecodeError):
            before = ""
        pairs.append((before, str(tool_input.get("content") or "")))
    if "new_string" in tool_input:
        pairs.append((str(tool_input.get("old_string") or ""), str(tool_input.get("new_string") or "")))
    for edit in tool_input.get("edits") or []:
        if isinstance(edit, dict):
            pairs.append((str(edit.get("old_string") or ""), str(edit.get("new_string") or "")))
    added: list[str] = []
    for old, new in pairs:
        standing = {line.strip() for line in APPROVED_LINE.findall(old)}
        added += [line for line in APPROVED_LINE.findall(new) if line.strip() not in standing]
    return "\n".join(added)


def check_file(tool_name: str, tool_input: dict, cwd: str, verdict: Verdict) -> None:
    raw = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path") or ""
    if tool_name in ("Grep", "Glob"):
        root = resolve(str(raw), cwd) if raw else cwd
        pattern = str(tool_input.get("glob") or "") if tool_name == "Grep" else ""
        if tool_name == "Grep" and (is_secret(root) or (pattern and is_secret(pattern, shell_glob=False)) or any(is_under(root, HOME / name) for name in SECRET_FOLDERS)):
            verdict.add(DENY, "A search inside a secrets file or a folder of credentials. Secret files are neither read nor written by Claude.")
        return
    if not raw:
        return
    path = resolve(str(raw), cwd)
    if SECRET_PATH.search(path):
        verdict.add(DENY, f"'{raw}' is a secrets file: Claude neither reads nor writes it.")
    if tool_name == "Read":
        if path.casefold() == str(HOME / ".claude.json").casefold():
            verdict.add(DENY, f"'{raw}' holds the tokens of this machine's Claude Code: Claude does not read it.")
        return
    verdict.text = added_approvals(tool_input, path)
    check_place(path, str(raw), verdict, "A change of")
    if is_under(path, ROOT / "docs"):
        verdict.add(ASK, "A change in docs/: documents as received are changed only with the developer's confirmation.")
    split = repo_split(path)
    if split:  # what is written into a team repository must not carry text of this folder
        texts = [str(tool_input.get(key) or "") for key in ("content", "new_string", "new_source")]
        texts += [str(edit.get("new_string") or "") for edit in tool_input.get("edits") or [] if isinstance(edit, dict)]
        for pattern, name in FRAMEWORK_MARKERS:
            found = pattern.search("\n".join(texts))
            if found:
                verdict.add(ASK, f"The text written into {split[0]} holds {name} ('{found.group(0)}'). Nothing of this working folder goes into a team repository.")


def strings_in(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in strings_in(item)]
    if isinstance(value, list):
        return [text for item in value for text in strings_in(item)]
    return []


def in_scope(event: dict) -> bool:
    """The guard speaks only when the call touches this working folder: the session stands in it, or a
    word of the call names a path in it (relative to where the session stands, with `~` or `$HOME`)."""
    if SCOPE_ALL:
        return True
    cwd = str(event.get("cwd") or "")
    for place in (cwd, os.environ.get("CLAUDE_PROJECT_DIR")):
        if place and (is_under(os.path.realpath(place), ROOT) or is_under(os.path.normpath(place), ROOT)):
            return True
    base = os.path.realpath(cwd) if cwd else "/"
    for text in strings_in(event.get("tool_input") or {}):
        if str(ROOT).casefold() in text.casefold():
            return True
        for word in re.split(r"[\s'\"=;|&()<>,]+", text)[:600]:
            if not word or len(word) > 500:
                continue
            word = word.replace("${HOME}", "~").replace("$HOME", "~")
            if is_under(os.path.normpath(os.path.join(base, os.path.expanduser(word))), ROOT):
                return True
    return False


def decide(event: dict) -> Verdict:
    verdict = Verdict()
    verdict.agent = str(event.get("agent_type") or "").strip().lower()
    if not in_scope(event):
        return verdict
    tool_name = str(event.get("tool_name") or "")
    tool_input = event.get("tool_input") or {}
    cwd = str(event.get("cwd") or ROOT)
    if verdict.agent == INBOX_MONITOR:
        check_monitor(tool_name, tool_input, cwd, verdict)
        if verdict.level == DENY:
            return verdict
    if tool_name == "Bash":
        verdict.text = str(tool_input.get("command") or "")
        analyze(verdict.text, cwd, verdict)
    elif tool_name == "Skill":
        check_skill(tool_input, verdict)
    elif tool_name.startswith("mcp__"):
        check_mcp(tool_name, tool_input, cwd, verdict)
    elif tool_name in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob"):
        check_file(tool_name, tool_input, cwd, verdict)
    elif tool_name == "WebFetch":
        check_url(str(tool_input.get("url") or ""), verdict, "A fetch of")
    elif tool_name in ("CronCreate", "RemoteTrigger") and str(tool_input.get("action") or "create") not in ("list", "get"):
        verdict.add(ASK, "Work that is scheduled or runs elsewhere starts later, without the developer watching and without the guard of this folder.")
    elif tool_name in ("PublishPlugin", "ShareOnboardingGuide"):
        verdict.add(ASK, f"{tool_name} uploads content of this machine to a service outside it.")
    elif tool_name == "Agent" and str(tool_input.get("isolation") or "") == "remote":
        verdict.add(ASK, "An agent in the cloud does not load the guard and the lists of this folder.")
    if verdict.git_slow and verdict.level != DENY:
        verdict.add(DENY, "git did not answer within the guard's time budget, so the call could not be checked. Run it again.")
    if (
        verdict.standard
        and verdict.single
        and not verdict.agent
        and verdict.level == ASK
        and set(verdict.reasons) <= verdict.routine
    ):
        verdict.level = ALLOW
        verdict.reasons = [f"{verdict.standard}: a standard step of /task in its exact form."]
    mode = str(event.get("permission_mode") or "")
    if verdict.level == ASK and mode in NO_PROMPT_MODES:
        verdict.level = DENY
        verdict.reasons = [f"This session runs in the mode '{mode}', which does not prompt, so what would ask is refused. Switch the session to the default or auto mode. " + " | ".join(verdict.reasons)]
    return verdict


def main() -> int:
    event = json.load(sys.stdin)
    verdict = decide(event)
    if verdict.level == PASS:
        return 0
    reason = "Guard: " + " | ".join(verdict.reasons)
    if verdict.level == ASK and verdict.detail:
        reason += "\n\n" + verdict.detail
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": verdict.level,
                "permissionDecisionReason": reason,
            }
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # fail closed
        print(f"guard.py failed ({type(error).__name__}: {error}); the call is blocked. Fix .claude/hooks/guard.py.", file=sys.stderr)
        sys.exit(2)
