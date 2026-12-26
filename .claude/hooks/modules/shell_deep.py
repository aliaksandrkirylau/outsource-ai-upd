"""Guard module: deeper reading of shell commands. On when "shell_deep" stands in "modules" of guard_config.json.

Best effort, on top of the core (which already reads bash -c, eval, $(...), pipes into a shell):
  - a shell script that is run (bash x.sh, ./x.sh, source x.sh) is read and its lines go through the guard;
  - inline interpreter code (python -c, node -e, ruby -e, perl -e): the command strings given to a process call
    (system, run, Popen, execSync and the like) go through the guard; reading the whole environment asks;
  - an interpreter that reads its program from a pipe asks;
  - echo, printf or printenv of a secret-named variable (GITHUB_TOKEN, DB_PASSWORD; not MAX_TOKENS) is refused;
  - ps with the BSD `e` option (prints the environment of processes) is refused.
Left out on purpose: scanning the arguments of every program for command phrases (it refused harmless commands
such as `pytest -k 'git commit'` or `npm view git-commit-msg`), and the reading of Python or Node script files.
"""
import os
import re

SECRET_NAME = re.compile(r"(?i)(?:^|_)(?:SECRET|PASSWORD|PASSWD|TOKEN|API_?KEY|ACCESS_KEY|PRIVATE_KEY|CREDENTIALS?)$")
INLINE = {"python": "-c", "python3": "-c", "py": "-c", "node": "-e", "ruby": "-e", "perl": "-e"}
PROCESS_CALL = re.compile(r"(?:system|popen|run|call|check_call|check_output|Popen|getoutput|execSync|spawnSync"
                          r"|exec|spawn)\s*\(\s*(\[[^\]]*\]|'[^']*'|\"[^\"]*\"|`[^`]*`)")
WHOLE_ENV = re.compile(r"os\.environ(?!\s*(?:\[|\.get|\.setdefault))|process\.env(?!\s*[.\[])|ENV\.to_h")
MAX_SCRIPT = 200000


def literal_command(text):
    """The command a process call runs: a string literal, or a list of string literals joined."""
    if text.startswith("["):
        items = re.findall(r"'([^']*)'|\"([^\"]*)\"", text)
        return " ".join(a or b for a, b in items)
    return text[1:-1]


def check(ctx, argv, env, seg, cwd):
    prog, args = ctx.prog(argv[0]), argv[1:]
    base = re.sub(r"\d+(\.\d+)?$", "", prog) if prog.startswith("python") else prog
    if base == "python" and prog != "python":
        base = "python3"
    if prog in ("echo", "printf", "print", "printenv"):
        names = args if prog == "printenv" else re.findall(r"(?i)\$\{?(?:env:)?(\w+)", " ".join(args))
        bad = [n for n in names if SECRET_NAME.search(n)]
        if bad:
            ctx.deny(f"this prints the secret-named variable {bad[0]}")
    if prog == "ps" and args and not args[0].startswith("-") and "e" in args[0]:
        ctx.deny("ps with the e option prints the environment of processes, secrets included")
    flag = INLINE.get(base)
    if flag:
        code = next((args[k + 1] for k, a in enumerate(args[:-1]) if a == flag or a == "-p" and base == "node"), None)
        if code is not None:
            for found in PROCESS_CALL.findall(code):
                command = literal_command(found)
                if command.strip():
                    ctx.check_command(command, cwd)
            if WHOLE_ENV.search(code):
                ctx.ask("this inline code reads the whole environment, secrets included")
        elif not [a for a in args if not a.startswith("-")] and seg.get("stdin") is None:
            ctx.ask(f"{prog} reads its program from a pipe")
    script = None
    if prog in ("bash", "sh", "zsh", "dash", "ksh", "source", "."):
        rest = [a for a in args if not a.startswith("-")]
        if rest and not any(re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", a) for a in args):
            script = rest[0]
    elif "/" in argv[0] and (argv[0].endswith(".sh") or not os.path.splitext(argv[0])[1]):
        script = argv[0]
    if script:
        path = ctx.path(script, cwd)
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                body = handle.read(MAX_SCRIPT + 1)
        except OSError:
            return
        if len(body) > MAX_SCRIPT:
            return ctx.ask(f"the script {script} is too long to read")
        first = body.split("\n", 1)[0]
        if prog in ("bash", "sh", "zsh", "dash", "ksh", "source", ".") or re.match(r"#!.*\b(ba|z|da|k)?sh\b", first):
            ctx.check_command(body, cwd)
