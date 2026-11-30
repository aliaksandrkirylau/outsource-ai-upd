"""Guard module: cloud and deploy are read-only. On when "cloud" stands in "modules" of guard_config.json.

Reads the "cloud" section of guard_config.json:
  programs        program name -> value_options (options that take a value), read and never patterns.
                  A pattern is words matched in order against the command's words (shell globs, `*` is any
                  word); a word that starts with `-` must appear among the options. A command of a listed
                  program is refused when it matches a never pattern, and, when the program has a read list,
                  also when it matches no read pattern. A program without a read list is checked by never only.
  runners         task runners (make, just...) whose targets are checked against deploy_targets.
  deploy_targets  target name globs that deploy, release or destroy.
  deploy_scripts  script file name globs that deploy (run directly or through an interpreter).
  refuse_env      environment variable name globs that switch a script into a production or no-confirm mode.
Everything refused here is run by the developer by hand.
"""
import fnmatch
import os

INTERPRETERS = {"bash", "sh", "zsh", "dash", "python", "python3", "node", "ruby", "perl", "uv", "poetry"}
RUNNER_VALUE_OPTIONS = {"-f", "-C", "-j", "-l", "-o", "-W", "--file", "--directory", "--justfile", "-d"}


def words_and_options(args, value_options):
    words, options, i = [], set(), 0
    while i < len(args):
        a = args[i]
        if a.startswith("-") and len(a) > 1:
            options |= {a, a.split("=")[0]}
            i += 1 if a in value_options and "=" not in a else 0
        else:
            words.append(a)
        i += 1
    return words, options


def matches(pattern, words, options):
    parts = pattern.split()
    need = [p for p in parts if not p.startswith("-")]
    return (len(words) >= len(need) and all(fnmatch.fnmatchcase(w, p) for w, p in zip(words, need))
            and all(p in options for p in parts if p.startswith("-")))


def hit(name, patterns):
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def check(ctx, argv, env, seg, cwd):
    cloud = ctx.cfg.get("cloud", {})
    prog, args = os.path.basename(argv[0]), argv[1:]
    assigned = list(env) + [a.split("=", 1)[0] for a in args if "=" in a and not a.startswith("-")]
    for name in assigned:
        if hit(name, cloud.get("refuse_env", [])):
            ctx.deny(f"{name} switches a script into a mode the guard refuses (cloud.refuse_env)")
    spec = cloud.get("programs", {}).get(prog)
    if spec is not None:
        words, options = words_and_options(args, set(spec.get("value_options", [])))
        shown = " ".join([prog] + words[:3])
        if any(matches(p, words, options) for p in spec.get("never", [])):
            return ctx.deny(f"{shown}: prints credentials, pushes or logs in (cloud.programs.{prog}.never)")
        if "read" in spec and not any(matches(p, words, options) for p in spec["read"]):
            return ctx.deny(f"{shown}: not on the read list (cloud.programs.{prog}.read). Cloud and deploy are "
                            "read-only here; the developer runs it by hand")
    if prog in cloud.get("runners", []):
        words, _ = words_and_options(args, RUNNER_VALUE_OPTIONS)
        targets = [w for w in words if "=" not in w]
        for target in targets:
            if hit(target, cloud.get("deploy_targets", [])):
                ctx.deny(f"{prog} {target} deploys, releases or destroys (cloud.deploy_targets)")
    script = prog
    if prog in INTERPRETERS:
        rest = [a for a in args if not a.startswith("-") and a not in ("run", "exec")]
        script = os.path.basename(rest[0]) if rest else ""
    if script and hit(script, cloud.get("deploy_scripts", [])):
        ctx.deny(f"{script} is a deploy script (cloud.deploy_scripts): the developer runs it by hand")
