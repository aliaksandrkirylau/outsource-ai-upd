#!/usr/bin/env python3
"""PreToolUse guard (settings.json; values in guard_config.json): deny or ask with a reason, or no opinion; never allow.
Any failure exits non-zero, which the hook command turns into exit 2 (blocked). A filter for the usual forms of a
command, not a sandbox. Paths are compared with forward slashes, on Windows in any case and in the Git Bash form too.
Tests: sh .claude/scripts/py.sh .claude/hooks/test_guard.py"""
import fnmatch, importlib.util, json, os, re, shlex, subprocess, sys  # noqa: E401
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, LOADED = HERE.parents[1], {}
NT = os.name == "nt"
REPAIR = ("Repair by hand in a terminal, in the working folder: run sh .claude/scripts/py.sh "
          ".claude/hooks/test_guard.py and fix what it names in .claude/hooks/ (or restore that folder from git). "
          "Until then guarded calls are blocked.")
AI_MARKS = re.compile("(?i)co-authored-by:[^\\n]*(claude|anthropic)|generated (with|by) \\[?claude|claude\\.ai/code"
                      "|noreply@anthropic\\.com|\U0001F916|\\b(written|generated|created|authored) (by|with|using) "
                      "(an? )?(ai|claude|llm)\\b")
STRONG_SECRETS = re.compile(r"AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}"
                            r"|\bgithub_pat_\w{20,}|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bsk-(ant-)?[A-Za-z0-9_-]{20,}"
                            r"|\bAIza[0-9A-Za-z_-]{35}")
SECRET_ASSIGN = re.compile(r"(?i)\b(password|passwd|secret|api_?key|access_?token|auth_?token|client_secret)\b"
                           r"\s*[:=]\s*['\"]?[A-Za-z0-9/+_.-]{12,}")
AI_BRANCH = re.compile(r"(?i)claude|anthropic")
OPS = re.compile(r"&>>|&>|>>|>&|>\||<<<|<&|<>|&&|\|\||\|&|;;|[;&|()<>]")
REDIRECTS = {">", ">>", ">|", "&>", "&>>", "<", "<>", ">&", "<&", "<<<"}
WRITE_REDIRECTS = {">", ">>", ">|", "&>", "&>>", "<>"}
HEREDOC = re.compile(r"(?<!<)<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2")
SUBST = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
LISTING = {"ls", "stat", "test", "[", "[[", "file", "du", "which", "cd", "wc", "touch", "mkdir"}
WRAPPERS = {"command": "", "builtin": "", "exec": "", "nohup": "", "noglob": "", "time": "", "env": "uSC",
            "nice": "n", "timeout": "sk", "stdbuf": "ioe", "xargs": "nILPdEsa", "sudo": "ugCh", "winpty": "",
            "wsl": "du"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
NESTED_CLAUDE = {"--dangerously-skip-permissions", "--allow-dangerously-skip-permissions", "--settings",
                 "--setting-sources", "--permission-mode"}
GIT_READ = set("status log diff show blame rev-parse ls-files ls-remote ls-tree fetch describe shortlog reflog "
               "cat-file grep merge-base name-rev rev-list help for-each-ref show-ref check-ignore version cherry "
               "whatchanged "
               "count-objects range-diff annotate show-branch check-attr verify-commit".split())
GIT_NEVER = {"filter-branch", "filter-repo", "update-ref", "send-pack", "receive-pack", "replace"}
GIT_VALUED = set("-m --message -F --file -C -c -t --trailer --author -b -B -o --push-option --repo --orphan "
                 "--reuse-message --reedit-message".split())
GH_READ = {"pr": "view list diff checks status", "issue": "view list status", "run": "view list watch",
           "workflow": "view list", "release": "view list", "repo": "view", "label": "list", "cache": "list",
           "search": "*", "status": "*", "help": "*", "version": "*"}
GH_NEVER = {"pr merge", "gist create", "gist edit", "repo create", "repo delete", "repo fork", "repo archive",
            "repo rename", "repo edit", "ssh-key add", "gpg-key add"}
GH_VALUED = set("-R --repo -t --title -b --body -F --body-file -n --notes --notes-file -H --head -B --base -X "
                "--method -f --field --raw-field --input -q --jq --template".split())

def real(path):  # the resolved path with forward slashes; a network name is not looked up
    path = re.sub(r"^[\\/]{2}[?.][\\/]", "", path) if NT else path
    try:
        path = os.path.normpath(path) if NT and re.match(r"[\\/]{2}", path) else os.path.realpath(path)
    except (OSError, ValueError): path = os.path.normpath(path)
    return path.replace(os.sep, "/")

def native(token):  # Git Bash and WSL forms of a Windows path: /d/x, /cygdrive/d/x, /mnt/d/x, /tmp/x
    if NT and token.startswith("/"):
        token = re.sub(r"^/(?:cygdrive/|mnt/)?([A-Za-z])(?=/|$)", r"\1:/", token)
        token = re.sub(r"^/tmp(?=/|$)", lambda m: os.environ.get("TEMP", "/tmp"), token)
    return token

def fold(path): return path.lower() if NT else path  # Windows does not tell upper from lower case in a name

def program(word):  # the bare name: git for git, /usr/bin/git and D:\Git\cmd\git.exe
    return re.sub(r"(?i)\.(exe|cmd|bat|com)$", "", fold(re.split(r"[\\/]" if NT else "/", word)[-1]))

class Ctx:  # one decision: the config, the folder, the working directory and what was found
    def __init__(self, cfg, root, cwd, mods=()):
        self.cfg, self.root, self.mods = cfg, real(str(root)), list(mods)
        self.cwd, self.found, self.depth = real(native(cwd or self.root)), [], 0
    def deny(self, why): self.found.append(("deny", why))
    def ask(self, why): self.found.append(("ask", why))
    def path(self, token, cwd=None): return real(os.path.join(cwd or self.cwd, native(os.path.expanduser(token))))
    def prog(self, word): return program(word)
    def is_secret(self, p):
        return glob_hit(p, self.cfg["secret_paths"]) and not glob_hit(p, self.cfg["secret_exceptions"])
    def under(self, path, names):
        return any(fold(path + "/").startswith(fold(f"{self.root}/{n}".rstrip("/") + "/")) for n in names)
    def value(self, key):  # a config value; None, with an ask, while it still holds a placeholder
        if "{{" in json.dumps(self.cfg[key]):
            return self.ask(f"'{key}' in .claude/hooks/guard_config.json is still a placeholder: fill it")
        return self.cfg[key]
    def in_repo(self, path):  # the path inside its team clone or task worktree, or None
        wt, repos = self.cfg["worktrees_dir"], self.cfg["repos_dir"]
        base = wt if self.under(path, [wt]) else repos if self.under(path, [repos]) else None
        parts = path[len(f"{self.root}/{base}") + 1:].split("/", 1) if base else []
        return parts[1] if len(parts) > 1 else None
    def check_command(self, text, cwd=None, shell="bash"):  # bash -c, eval, $(...), a here-document, a script
        if self.depth >= 3: return self.ask("commands nested too deep to read")
        self.depth += 1
        check_shell(self, text, cwd or self.cwd, shell)
        self.depth -= 1

def glob_hit(path, patterns):  # a pattern without a slash is tried on the file name, one with one on the path end
    path = fold(path)
    name = path.rstrip("/").rsplit("/", 1)[-1]
    return any(fnmatch.fnmatchcase(path, p) or fnmatch.fnmatchcase(path, "*/" + p) if "/" in p
               else fnmatch.fnmatchcase(name, p) for p in map(fold, patterns))

def opts(args, valued):  # {option: [value or None]} and the positional words; valued: options that take a value
    found, pos, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            found["--"], pos = [None], pos + args[i + 1:]
            break
        if a.startswith("--"):
            name, eq, val = a.partition("=")
            if not eq and name in valued and i + 1 < len(args): val, i = args[i + 1], i + 1
            found.setdefault(name, []).append(val if eq or name in valued else None)
        elif a.startswith("-") and len(a) > 1:
            for j, ch in enumerate(a[1:], 2):
                if "-" + ch in valued:
                    found.setdefault("-" + ch, []).append(a[j:] or (args[i + 1] if i + 1 < len(args) else ""))
                    i += 0 if a[j:] else 1
                    break
                found.setdefault("-" + ch, []).append(None)
        else:
            pos.append(a)
        i += 1
    return found, pos

def check_text(ctx, text, what, team=True, code=False):  # a commit or pull request text, a file written into a clone
    mark, soft = AI_MARKS.search(text), ctx.ask if code else ctx.deny
    if mark: ctx.deny(f"{what} carries an AI mark ({mark.group(0)!r}): nothing outgoing names AI tooling")
    if STRONG_SECRETS.search(text) or not code and SECRET_ASSIGN.search(text):
        soft(f"{what} holds something that looks like a secret")
    folders = "|".join(map(re.escape, ctx.cfg["text_paths"]))
    found = team and re.search(r"(?<![\w./-])(?:%s)[/\\][\w./\\-]*" % folders, text)
    if found: soft(f"{what} names this folder's private path {found.group(0)!r}")
    ids = team and not code and re.search(r"\b(?:%s)\b" % "|".join(ctx.cfg["internal_ids"]), text)
    if ids: ctx.ask(f"{what} holds {ids.group(0)!r}, which looks like an internal kb ID: no kb ID goes out")

def prepare(text):  # lift here-documents, make unquoted newlines ';', drop comments; returns the text and the bodies
    bodies = []
    while True:
        m = HEREDOC.search(text)
        eol = text.find("\n", m.end()) if m else -1
        if eol < 0: break
        lines = text[eol + 1:].split("\n")
        end = next((k for k, l in enumerate(lines) if (l.lstrip("\t") if m.group(1) else l) == m.group(3)), None)
        if end is None: raise ValueError("unterminated here-document")
        bodies.append(("\n".join(lines[:end]), not m.group(2)))
        text = f"{text[:m.start()]} __HDIN{len(bodies) - 1}__ {text[m.end():eol + 1]}" + "\n".join(lines[end + 1:])
    text = re.sub(r"\$\(\s*cat\s+__HDIN(\d+)__\s*\)", r"__HDTEXT\1__", text)
    out, quote, i = [], None, 0
    while i < len(text):
        c, step = text[i], 1
        if c == "\\" and quote != "'" and i + 1 < len(text):
            c, step = "" if quote is None and text[i + 1] == "\n" else text[i:i + 2], 2
        elif quote or c in "'\"":
            quote = None if c == quote else quote or c
        elif c == "\n":
            c = ";"
        elif c == "#" and (not out or out[-1][-1:] in " \t;&|("):
            end = text.find("\n", i)
            c, step = "", (end if end >= 0 else len(text)) - i
        out.append(c)
        i += step
    if quote: raise ValueError("unbalanced quotes")
    return "".join(out), bodies

def segments(text, bodies):  # simple commands as dicts: argv, redirects [(operator, target)], stdin text
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    segs, pending = [{"argv": [], "redir": [], "stdin": None}], None
    for tok in lex:
        if tok and set(tok) <= set("();<>|&"):
            for op in OPS.findall(tok):
                if op in REDIRECTS and segs[-1]["argv"][-1:] and segs[-1]["argv"][-1].isdigit():
                    segs[-1]["argv"].pop()  # the 2 of 2>file
                pending = op if op in REDIRECTS else segs.append({"argv": [], "redir": [], "stdin": None})
            continue
        hd = re.fullmatch(r"__HDIN(\d+)__", tok)
        if hd or pending == "<<<":
            segs[-1]["stdin"] = bodies[int(hd.group(1))][0] if hd else tok
        elif pending:
            segs[-1]["redir"] += [] if pending in (">&", "<&") else [(pending, tok)]
        else:
            segs[-1]["argv"].append(tok)
        pending = None
    return [s for s in segs if s["argv"] or s["redir"]]

def unwrap(argv):  # strip leading assignments and wrappers (env, timeout, xargs, sudo); returns argv, env, sudo
    env, sudo = {}, False
    while argv:
        if re.fullmatch(r"[A-Za-z_]\w*=.*", argv[0]):
            env[argv[0].split("=", 1)[0]], argv = argv[0].split("=", 1)[1], argv[1:]
            continue
        prog = program(argv[0])
        if prog not in WRAPPERS or prog == "command" and argv[1:2] in (["-v"], ["-V"]): break
        sudo, i = sudo or prog == "sudo", 1
        while i < len(argv) and (argv[i].startswith("-") or prog == "env" and "=" in argv[i]):
            if not argv[i].startswith("-"): env[argv[i].split("=", 1)[0]] = argv[i].split("=", 1)[1]
            i += 2 if len(argv[i]) == 2 and argv[i][1] in WRAPPERS[prog] else 1
        i += 1 if prog == "timeout" else 0
        if prog == "env" and i >= len(argv): return ["env"], env, sudo
        argv = argv[i:]
    return argv, env, sudo

def check_shell(ctx, command, cwd, shell="bash"):  # shell: bash, or powershell (read by powershell.py)
    try:
        if shell == "bash":
            text, bodies = prepare(command)
            segs, inner = segments(text, bodies), []
        else:
            text, bodies, (segs, inner) = "", [], load("powershell").segments(ctx, command)
    except ValueError as error: return ctx.ask(f"the guard cannot read this command ({error})")
    for part in inner: ctx.check_command(part, cwd, shell)
    for a, b in SUBST.findall("\n".join([text] + [body for body, expands in bodies if expands])):
        ctx.check_command(a or b, cwd)
    reads, into = [], []
    for seg in segs:
        raw = seg["argv"]
        seg["argv"] = [re.sub(r"__HDTEXT(\d+)__", lambda m: bodies[int(m.group(1))][0], a) for a in raw]
        cwd = check_segment(ctx, seg, raw, cwd, reads, into)
    private = ctx.cfg["private_paths"]
    if any(ctx.under(w, [ctx.cfg["repos_dir"]]) for w in into) and any(ctx.under(r, private) for r in reads):
        ctx.deny("this copies content of this working folder (kb, outbox, local, docs, guide, .claude) into a team "
                 "repository: nothing of this folder goes into product/")

def check_wrapped(ctx, argv, env):  # checks.py run [options] -- <command>; returns the part before the --
    end = argv.index("--") if "--" in argv else len(argv)
    outer, inner = argv[:end], argv[end + 1:]
    if not inner:
        ctx.ask("the guard cannot find the command of checks.py run (it goes after --)")
        return outer
    given = opts(outer, {"--d", "--di", "--dir", "--kind", "--budget"})[0]  # argparse takes a shortened --dir too
    folder = next((given[name][-1] for name in ("--dir", "--di", "--d") if name in given), None) or "product"
    text = inner[0] if len(inner) == 1 else " ".join(map(shlex.quote, inner))
    ctx.check_command("".join(f"{k}={shlex.quote(v)} " for k, v in env.items()) + text, ctx.path(folder, ctx.root))
    return outer

def check_segment(ctx, seg, raw, cwd, reads, into):  # one simple command; returns the cwd for the next (cd is followed)
    argv, env, sudo = unwrap(seg["argv"])
    if argv and program(argv[0]) in SHELLS and argv[1:] and argv[1].endswith("py.sh") and \
            ctx.path(argv[1], cwd).endswith("/.claude/scripts/py.sh"):
        argv = ["python3"] + argv[2:]  # the launcher: what follows is a Python command line
    at = next((k for k, a in enumerate(argv[:6]) if a.endswith("checks.py")
               and ctx.path(a, cwd).endswith("/.claude/scripts/checks.py")), None)
    if at is not None and argv[at + 1:at + 2] == ["run"]:  # the command after -- is judged as if typed directly
        argv = check_wrapped(ctx, argv, env)
    if sudo: ctx.ask("sudo runs the command as another user")
    if not argv: return cwd
    prog, args = program(argv[0]), argv[1:]
    if prog in ("cd", "pushd") and args: return ctx.path(args[0], cwd)
    paths = [ctx.path(p, cwd) for a in args if "://" not in a
             for p in {a, a.split("=", 1)[-1], a.lstrip("@"), a.rsplit(":", 1)[-1]} if p and not p.startswith("-")]
    paths += [ctx.path(t, cwd) for op, t in seg["redir"] if op == "<"]
    pos = [a for a in args if not a.startswith("-")]
    written = [ctx.path(t, cwd) for op, t in seg["redir"] if op in WRITE_REDIRECTS]
    written += [ctx.path(p, cwd) for p in (pos[-1:] if prog in ("cp", "mv", "install", "ln", "rsync") else
                                           pos if prog == "tee" else [])]
    into += written
    if prog in ("mv", "rm", "rmdir", "unlink", "truncate", "shred") or prog in ("sed", "perl") and \
            any(a.startswith("-i") for a in args):
        written += [ctx.path(p, cwd) for p in pos[(1 if prog in ("sed", "perl") else 0):]]
    reads += [p for p in paths if p not in written]
    listing = prog in LISTING or prog == "find" and not {"-exec", "-execdir", "-ok", "-okdir"} & set(args)
    if not listing and any(ctx.is_secret(p) for p in paths + written):
        ctx.deny("this names a secrets file (secret_paths in guard_config.json): secrets are never read or printed")
    if prog in ("env", "printenv") and not args or prog == "export" and args in ([], ["-p"]):
        ctx.deny("this prints the whole environment, secrets included")
    for w in written:
        if ctx.under(w, ["docs", ".claude", "CLAUDE.md"]):
            ctx.ask(f"this changes {w[len(ctx.root) + 1:]}: docs/ and the setup files change only on a yes")
        if glob_hit(ctx.in_repo(w) or "/", ctx.cfg["team_files"]):
            ctx.ask(f"this changes the team file {ctx.in_repo(w)} of a repository")
    if prog in SHELLS:
        if any("c" in a for a in args if re.fullmatch(r"-[a-zA-Z]+", a)):
            ctx.check_command(next((a for a in args if not a.startswith("-")), ""), cwd)
        elif seg["stdin"] is not None:
            ctx.check_command(seg["stdin"], cwd)
        elif not pos:
            ctx.ask("a shell that reads its commands from a pipe")
    elif prog in ("powershell", "pwsh", "cmd"):
        text = load("powershell").nested(ctx, prog, args)
        if text: ctx.check_command(text, cwd, "powershell")
    elif prog == "eval":
        ctx.check_command(" ".join(args), cwd)
    elif prog in ("git", "gh"):
        (check_git if prog == "git" else check_gh)(ctx, argv, env, seg, raw, cwd)
    elif prog == "claude" and {a.split("=")[0] for a in args} & NESTED_CLAUDE:
        ctx.deny("a nested claude with its own settings or permission mode would run without this guard")
    for mod in ctx.mods:
        mod.check(ctx, argv, env, seg, cwd)
    return cwd

def git(gitdir, *args):
    try:
        done = subprocess.run(["git", "-C", gitdir] + list(args), capture_output=True, encoding="utf-8",
                              errors="replace", timeout=4)
        return done.stdout if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired): return None

def read_file(ctx, name, base):
    try:
        return Path(ctx.path(name, base)).read_text(encoding="utf-8", errors="replace")[:200000]
    except OSError: return None

def branch_check(ctx, name, what):
    if any(fnmatch.fnmatchcase(name, p) for p in ctx.cfg["protected_branches"]):
        ctx.deny(f"{what} the protected branch '{name}': it changes only through a merged pull request")
    elif AI_BRANCH.search(name):
        ctx.deny(f"the branch name '{name}' carries an AI mark")

def check_git(ctx, argv, env, seg, raw, cwd):
    gitdir, i = cwd, 1
    while i < len(argv) and argv[i].startswith("-"):
        a, nxt = argv[i], argv[i + 1] if i + 1 < len(argv) else ""
        if a == "-C":
            gitdir = ctx.path(nxt, gitdir)
        elif a == "-c" and re.match(r"(?i)(user|author|committer)\.|core\.hookspath", nxt):
            ctx.deny(f"git -c {nxt.split('=')[0]} changes the identity or skips the hooks")
        elif a == "-c":
            ctx.ask(f"git -c {nxt.split('=')[0]}: a config value on the command line can make git run a program")
        elif a.split("=")[0] in ("--git-dir", "--work-tree", "--config-env"):
            ctx.ask(f"git {a.split('=')[0]} points git somewhere else")
        i += 2 if a in ("-C", "-c", "--git-dir", "--work-tree", "--config-env") else 1
    sub, args = (argv[i], argv[i + 1:]) if i < len(argv) else ("", [])
    if any(n.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_")) for n in env):
        ctx.deny("this sets the git identity through the environment")
    if set(env) & {"SKIP", "HUSKY", "HUSKY_SKIP_HOOKS", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}:
        ctx.deny("this skips or rewires the git hooks through the environment")
    own = ctx.under(gitdir, [""]) and not ctx.under(gitdir, [ctx.cfg["repos_dir"]])
    o, pos = opts(args, GIT_VALUED)
    if sub in GIT_READ or not sub: return
    if sub in GIT_NEVER: return ctx.deny(f"git {sub} rewrites refs or pushes past the checks")
    if "--no-verify" in o or sub == "commit" and "-n" in o: return ctx.deny("--no-verify skips the repository's hooks")
    if sub in ("commit", "push", "tag", "branch", "checkout", "switch") and any("$" in a or "`" in a for a in raw):
        ctx.ask("the guard cannot read this git command: it holds an expansion or a command substitution")
    for name in o.get("-b", []) + o.get("-B", []) + o.get("--orphan", []) + (pos if sub == "branch" else []):
        if AI_BRANCH.search(name or "") and sub in ("checkout", "switch", "worktree", "branch"):
            ctx.deny(f"the branch name '{name}' carries an AI mark")
    if sub in ("push", "commit"): return (check_push if sub == "push" else check_commit)(ctx, o, pos, seg, gitdir, own)
    if sub == "config":
        verb = pos[0] if pos[:1] in (["get"], ["list"], ["set"], ["unset"]) else ""
        keys = pos[1:] if verb else pos
        if verb in ("get", "list") or {"--get", "--get-all", "--get-regexp", "--list", "-l"} & set(o) or not (
                verb or len(keys) > 1 or any(k.startswith("--unset") for k in o)):
            return
        if re.match(r"(?i)(user|author|committer)\.|core\.hookspath$", (keys or [""])[0]):
            return ctx.deny(f"git config {keys[0]} changes the identity or the hooks")
        if "--global" in o or "--system" in o: return ctx.deny("this changes the machine's git config")
    if sub == "remote" and pos[:1] in (["add"], ["set-url"]): return ctx.deny("remote add or set-url redirects pushes")
    moves = set(o) & {"-d", "-D", "--delete", "-m", "-M", "-f"}
    if sub == "remote" and (not pos or pos[0] in ("show", "get-url")) or sub == "tag" and not pos and not o.get("-d") \
            or sub == "branch" and not moves and (not pos or {"--list", "-l"} & set(o)) \
            or sub in ("stash", "worktree") and pos[:1] in (["list"], ["show"]):
        return
    for name in pos if sub == "branch" and moves else []:
        branch_check(ctx, name, "this deletes or moves")
    ctx.ask(f"git {sub} changes the repository")

def check_push(ctx, o, pos, seg, gitdir, own):
    if own: return ctx.deny("this working folder's own history never leaves the machine")
    bad = set(o) & {"--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror", "--delete", "-d", "--all",
                    "--tags", "--prune", "--receive-pack", "--exec"}
    if bad:
        return ctx.deny(f"git push {sorted(bad)[0]} (force, delete, mirror, all, tags, remote program) is not run")
    org = ctx.value("github_org") if pos and re.search(r"[:@\\]|^[./~]", pos[0]) else None
    if org and not re.search(r"github\.com[:/]%s/" % re.escape(org), pos[0], re.I):
        return ctx.deny("this pushes to a repository outside the organisation in guard_config.json")
    targets = []
    for spec in pos[1:] or ["HEAD"]:
        dst = spec.split(":")[-1].replace("refs/heads/", "")
        if spec.startswith(("+", ":")) or dst.startswith("refs/tags/"):
            return ctx.deny(f"the refspec '{spec}' forces, deletes or pushes a tag")
        dst = (git(gitdir, "symbolic-ref", "--short", "-q", "HEAD") or "").strip() if dst in ("HEAD", "@") else dst
        if not dst: return ctx.ask("the guard cannot read the current branch of this push")
        branch_check(ctx, dst, "this pushes to")
        targets.append(dst)
    ticket = ctx.value("ticket_key")
    pattern = ctx.cfg["task_branch"].replace("{ticket}", ticket or "")
    odd = ticket and [t for t in targets if not fnmatch.fnmatchcase(t, pattern)]
    ctx.ask(f"push of {', '.join(targets)}" + (f" (not a task branch: {pattern})" if odd else ""))

def check_commit(ctx, o, pos, seg, gitdir, own):
    if "--author" in o: return ctx.deny("--author changes the identity of the commit")
    texts = [t or "" for t in o.get("-m", []) + o.get("--message", []) + o.get("--trailer", [])]
    texts += [seg["stdin"] if f == "-" else read_file(ctx, f, gitdir) for f in o.get("-F", []) + o.get("--file", [])]
    if None in texts or set(o) & {"-C", "-c", "--reuse-message", "--reedit-message"} or not texts \
            and "--no-edit" not in o:
        ctx.ask("the guard cannot read this commit message")
    check_text(ctx, "\n".join(t for t in texts if t), "the commit message", team=not own)
    branch = (git(gitdir, "symbolic-ref", "--short", "-q", "HEAD") or "").strip()
    if branch and not own:
        branch_check(ctx, branch, "this commits on")
    staged = git(gitdir, "diff", "--cached", "--name-only", "-z")  # -z: git escapes a Cyrillic name without it
    diff = git(gitdir, "diff", "--cached", "-U0", "--no-color")
    if staged is None or diff is None: return ctx.ask("the guard cannot read the staged changes")
    for name in filter(None, staged.split("\0")):
        if ctx.is_secret(name): ctx.deny(f"the secrets file {name} is staged")
        elif not own and glob_hit(name, ctx.cfg["team_files"]): ctx.ask(f"the team file {name} is staged")
    if STRONG_SECRETS.search("\n".join(l for l in diff[:2000000].splitlines() if l.startswith("+"))):
        ctx.deny("the staged changes hold something that looks like a secret")
    partial = " (with -a or paths only the index was checked)" if set(o) & {"-a", "--all", "-i", "-o", "--"} else ""
    ctx.ask(f"commit on {branch or 'a detached HEAD'}{partial}")

def check_gh(ctx, argv, env, seg, raw, cwd):
    o, pos = opts(argv[1:], GH_VALUED)
    group, cmd = (pos + ["", ""])[:2]
    if group in GH_READ and (GH_READ[group] == "*" or cmd in GH_READ[group].split()) or \
            group == "auth" and cmd == "status" and not {"-t", "--show-token"} & set(o):
        return
    if group == "auth" and cmd in ("login", "logout", "refresh", "setup-git", "switch"):
        return ctx.ask(f"gh auth {cmd} changes the GitHub login")
    if f"{group} {cmd}" in GH_NEVER or group in ("secret", "auth") or group == "pr" and cmd == "review" and \
            {"-a", "--approve"} & set(o):
        return ctx.deny(f"gh {group} {cmd} is never run here (merge, approve, tokens, new repos, gists, secrets)")
    if any("$" in a or "`" in a for a in raw):
        ctx.ask("the guard cannot read this gh command: it holds an expansion or a command substitution")
    repo = (o.get("-R") or o.get("--repo") or [None])[0]
    org = ctx.value("github_org") if repo else None
    if org and repo.split("/")[0].lower() != org.lower():
        return ctx.deny(f"gh writes only to repositories of the organisation, not {repo}")
    if any(AI_BRANCH.search(h or "") for h in o.get("-H", []) + o.get("--head", [])):
        ctx.deny("the head branch name carries an AI mark")
    api = group == "api"
    fields = [f or "" for k in ("-f", "--field", "--raw-field") + (("-F",) if api else ()) for f in o.get(k, [])]
    files = [f for k in ("--body-file", "--notes-file") + (() if api else ("-F",)) for f in o.get(k, [])]
    files += [v[1:] for v in (f.split("=", 1)[-1] for f in fields) if v.startswith("@")] + o.get("--input", [])
    texts = [t or "" for k in ("-t", "--title", "-b", "--body", "-n", "--notes") for t in o.get(k, [])]
    texts += [f.split("=", 1)[-1] for f in fields]
    for src in files:
        texts.append(seg["stdin"] if src == "-" else read_file(ctx, src or "", cwd))
        if texts[-1] is None: ctx.ask(f"the guard cannot read the text file {src}")
    text = "\n".join(t for t in texts if t)
    if api:
        method = (o.get("-X") or o.get("--method") or ["POST" if fields or "--input" in o else "GET"])[0].upper()
        endpoint = pos[1] if len(pos) > 1 else ""
        if endpoint == "graphql" and not re.search(r"\bmutation\b", text) or endpoint != "graphql" and method == "GET":
            return
        if re.search(r"(?i)merge\w*PullRequest|PullRequestAutoMerge|\bAPPROVE\b", text) if endpoint == "graphql" \
                else re.search(r"/merge\b", endpoint) or re.search(r"(?i)\bevent=approve\b", " ".join(fields)):
            return ctx.deny("this API call merges or approves a pull request")
        cmd = f"{method} {endpoint}"
    check_text(ctx, text, f"the text of gh {group} {cmd}")
    ctx.ask(f"gh {group} {cmd} writes to GitHub")

def check_mcp(ctx, tool):
    server, _, name = tool[5:].partition("__")
    for pattern, extra in ctx.cfg["connectors"].items():
        if fnmatch.fnmatchcase(server, pattern):
            words = [w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", name)]
            if name in extra or set(words[:2]) & set(ctx.cfg["read_verbs"] + extra) and \
                    not set(words) & set(ctx.cfg["write_words"]):
                return
            return ctx.deny(f"{tool} is not a read: connectors are read-only here (the developer posts by hand)")

def check_file_tool(ctx, tool, inp):
    for key in ("file_path", "path", "notebook_path"):
        path = ctx.path(inp[key]) if isinstance(inp.get(key), str) else None
        if path and ctx.is_secret(path):
            ctx.deny("this names a secrets file (secret_paths in guard_config.json): secrets are never read or written")
        inside = ctx.in_repo(path) if path and tool in ("Write", "Edit", "MultiEdit", "NotebookEdit") else None
        if inside is None: continue
        if glob_hit(inside, ctx.cfg["team_files"]): ctx.ask(f"this changes the team file {inside} of a repository")
        if not ctx.under(path, [ctx.cfg["worktrees_dir"]]):
            ctx.ask(f"this writes into a clone outside {ctx.cfg['worktrees_dir']}/ (a task works in its worktree)")
        parts = [inp.get("content"), inp.get("new_string"), inp.get("new_source")]
        parts += [e.get("new_string") for e in inp.get("edits") or [] if isinstance(e, dict)]
        check_text(ctx, "\n".join(p for p in parts if isinstance(p, str)), "the text written into a repository",
                   code=True)

def load(name, folder=HERE):  # a file missing or broken raises: the call is blocked
    if (folder, name) not in LOADED:
        spec = importlib.util.spec_from_file_location(f"guard_{name}", Path(folder) / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        LOADED[folder, name] = module
    return LOADED[folder, name]

def load_modules(cfg, folder=HERE / "modules"): return [load(name, folder) for name in cfg["modules"]]

def decide(event, cfg, root=ROOT, mods=()):
    ctx = Ctx(cfg, root, event.get("cwd"), mods)
    tool, inp = event.get("tool_name", ""), event.get("tool_input") or {}
    if tool in ("Bash", "PowerShell"):
        check_shell(ctx, str(inp.get("command", "")), ctx.cwd, tool.lower())
    elif tool.startswith("mcp__"): check_mcp(ctx, tool)
    else: check_file_tool(ctx, tool, inp)
    for kind in ("deny", "ask"):
        why = "; ".join(list(dict.fromkeys(w for k, w in ctx.found if k == kind))[:3])
        if why and kind == "ask" and event.get("permission_mode") in ("bypassPermissions", "dontAsk"):
            return "deny", f"this mode cannot prompt, so the question is a refusal: {why}"
        if why: return kind, why
    return None, ""

def main():
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        cfg = json.loads((HERE / "guard_config.json").read_text(encoding="utf-8"))
        decision, reason = decide(event, cfg, ROOT, load_modules(cfg))
    except Exception as error:  # fail closed: the hook command turns every non-zero exit into exit 2
        sys.stderr.write(f"guard.py failed ({type(error).__name__}: {error}). {REPAIR}\n")
        sys.exit(2)
    if decision:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                                 "permissionDecisionReason": f"Guard: {reason}"}}))

if __name__ == "__main__":
    main()
