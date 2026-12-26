"""PowerShell reader of guard.py: turns a PowerShell command into the simple commands the guard judges for Bash.

segments(ctx, text) returns the same dicts as segments() in guard.py: cmdlets and aliases become the shell program
with the same effect (Get-Content: cat, Set-Content: tee, Remove-Item: rm), script blocks and parentheses become
commands of their own. What cannot be read (a program named by a variable, .NET calls, encoded commands) is asked;
unbalanced quotes or brackets raise ValueError, which the guard also turns into a question.
"""
import re

ALIASES = {alias: name for name, words in {
    "cat": "get-content gc type cat", "ls": "get-childitem gci dir ls get-item gi resolve-path",
    "tee": "set-content sc add-content ac out-file tee-object tee new-item ni clear-content clc",
    "cp": "copy-item copy cp cpi", "mv": "move-item move mv mi rename-item ren rni",
    "rm": "remove-item rm del erase rd ri rmdir", "cd": "set-location sl cd chdir", "pushd": "push-location pushd",
    "test": "test-path", "echo": "write-output write-host write echo",
    "eval": "invoke-expression iex", "start": "start-process saps start"}.items() for alias in words.split()}
SWITCHES = set("recurse r rec force f fo append a nonewline passthru whatif wi confirm cf raw wait noclobber container "
               "nonewwindow nnw".split())
PATHS = {"path", "p", "pa", "pat", "literalpath", "lp", "pspath", "filepath", "fp"}
ASSIGN = re.compile(r"(?s)\$(env:)?([\w:]+|\{[^}]*\})([+*/-]?=)?(.*)")
STATIC = re.compile(r"^\[([\w.]+)[^\]]*\]::(\w*)")
SAFE_TYPES = set("math string char int long double bool datetime datetimeoffset timespan guid convert version regex "
                 "uri console path environment encoding".split())
QUOTES = str.maketrans({0x2018: "'", 0x2019: "'", 0x201A: "'", 0x201B: "'", 0x201C: '"', 0x201D: '"', 0x201E: '"'})


def balanced(text, start):  # the end of a $( ... ) whose first bracket is at start
    depth = 0
    for i in range(start, len(text)):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if not depth:
            return i
    raise ValueError("unbalanced brackets")


def parse(text):  # [(argv, redirects, called through & or .)] and the $( ... ) found inside double quotes
    text = text.translate(QUOTES).replace("\r\n", "\n")
    segs, inner, stack, i, word, target = [], [], [], 0, None, None
    cur = {"argv": [], "redir": [], "stdin": None, "call": False}

    def new(call=False):
        return {"argv": [], "redir": [], "stdin": None, "call": call}

    def end():
        nonlocal word, target
        if word is not None:
            if target:
                cur["redir"] += [(target, word)] if word.lower() not in ("$null", "nul") else []
                target = None
            else:
                cur["argv"].append(word)
        word = None

    def close():
        end()
        if cur["argv"] or cur["redir"]:
            segs.append(cur)

    while i < len(text):
        c, two = text[i], text[i:i + 2]
        redirect = re.compile(r"[\d*]?>>?(&\d)?" if word is None else r">>?(&\d)?").match(text, i)
        if two in ("@'", '@"') and re.match(r"[ \t]*\n", text[i + 2:]):
            start = text.index("\n", i) + 1
            stop = text.find("\n" + two[::-1], start - 1)
            if stop < 0:
                raise ValueError("unterminated here-string")
            word = (word or "") + text[start:stop]
            inner += re.findall(r"\$\(([^()]*)\)", text[start:stop]) if two == '@"' else []
            i = stop + 3
            continue
        if word is None and (c == "#" or two == "<#"):
            stop = text.find("\n" if c == "#" else "#>", i)
            if stop < 0 and c != "#":
                raise ValueError("unterminated comment")
            i = len(text) if stop < 0 else stop + (0 if c == "#" else 2)
            continue
        if c == "`" and i + 1 < len(text):
            word = word if text[i + 1] == "\n" else (word or "") + text[i + 1]
            i += 2
            continue
        if c in "'\"":
            word, i = word or "", i + 1
            while True:
                if i >= len(text):
                    raise ValueError("unbalanced quotes")
                if text[i] == c:
                    if text[i + 1:i + 2] != c:
                        break
                    i += 1
                elif c == '"' and text[i] == "`" and i + 1 < len(text):
                    i += 1
                elif c == '"' and text[i:i + 2] == "$(":
                    stop = balanced(text, i + 1)
                    inner.append(text[i + 2:stop])
                    word += text[i:stop]
                    i = stop
                word += text[i]
                i += 1
            i += 1
        elif redirect:
            end()
            if not redirect.group(1):
                target = ">>" if ">>" in redirect.group(0) else ">"
            i = redirect.end()
        elif two == "${":
            stop = text.find("}", i)
            if stop < 0:
                raise ValueError("unbalanced brackets")
            word, i = (word or "") + text[i:stop + 1], stop + 1
        elif c in "({":
            word = None if word in ("$", "@") else word
            end()
            stack.append((cur, c))
            cur, i = new(), i + 1
        elif c in ")}":
            if not stack or stack[-1][1] != {")": "(", "}": "{"}[c]:
                raise ValueError("unbalanced brackets")
            close()
            cur = stack.pop()[0]
            word, i = "$()" if c == ")" else None, i + 1
            if word:
                end()
        elif c in ";|&\n":
            close()
            cur, i = new(c == "&" and two != "&&"), i + 1
        elif c in " \t\r,":
            end()
            i += 1
        else:
            word, i = (word or "") + c, i + 1
    close()
    if stack:
        raise ValueError("unbalanced brackets")
    return segs, inner


def params(args):  # the values given to path parameters, the other named values, the positional words
    paths, named, pos, i = [], {}, [], 0
    while i < len(args):
        match = re.match(r"[-\u2013\u2014\u2015]([A-Za-z]+)(?::(.*))?$", args[i], re.S)
        if not match:
            pos.append(args[i])
        elif match.group(1).lower() not in SWITCHES:
            name, value = match.group(1).lower(), match.group(2)
            if not value and i + 1 < len(args):
                i, value = i + 1, args[i + 1]
            paths += [value or ""] if name in PATHS else []
            named[name] = value or ""
        i += 1
    return paths, named, pos


def quoted(word):
    return "'" + word.replace("'", "''") + "'"


def translate(ctx, argv):  # a cmdlet or alias as the shell command with the same effect
    typed = argv[0].lower()
    name, args = ALIASES.get(typed, argv[0]), argv[1:]
    if typed in ("add-type", "invoke-wmimethod", "invoke-cimmethod") or typed == "new-object" and \
            re.search(r"(?i)diagnostics\.process|-com", " ".join(args)):
        ctx.ask(f"{argv[0]} can run any program: the guard cannot read it")
    if name in ("cat", "ls") and any(re.fullmatch(r"(?i)env:[\\/]?\*?", a) for a in args):
        return ["env"]
    if name not in ("tee", "cp", "mv", "rm", "eval", "start"):
        return [name] + args
    paths, named, pos = params(args)
    if name == "eval":
        text = " ".join(list(named.values()) + pos)
        if not text or "$" in text:
            return ctx.ask("the guard cannot read what Invoke-Expression runs")
        return ["powershell", "-Command", text]
    if name == "start":
        rest = [v for k, v in named.items() if "argumentlist".startswith(k)] + pos[0 if paths else 1:]
        return ["powershell", "-Command", " ".join(["&", quoted((paths + pos + [""])[0])] + rest)]
    if name == "rm":
        return ["rm"] + paths + pos
    if name == "tee":
        target = (paths or pos[:1] or [""])[0]
        target += "/" + named["name"] if "name" in named and typed in ("new-item", "ni") else ""
        return ["tee", target] if target else ["tee"]
    dest = next((v for k, v in named.items() if len(k) > 2 and (k in "destination" or k in "newname")), None)
    operands = paths + pos
    if dest is None:
        dest = operands.pop() if len(operands) > 1 else "."
    return [name] + operands + [dest]


def segments(ctx, text):
    segs, inner = parse(text)
    env, out = [], []
    for seg in segs:
        argv, call = seg["argv"], seg["call"]
        while argv:
            first = argv[0].lower()
            match = ASSIGN.match(argv[0])
            spaced = match and not match.group(3) and re.fullmatch(r"[+*/-]?=", (argv + ["", ""])[1])
            if first == "return" or first == "." and len(argv) > 1:
                call, argv = call or first == ".", argv[1:]
            elif match and not call and (spaced or match.group(3)):
                rest = argv[2:] if spaced else ([match.group(4)] if match.group(4) else []) + argv[1:]
                name = match.group(2)
                if match.group(1) or name.lower().startswith("env:"):
                    env.append(f"{name[4:] if not match.group(1) else name}={' '.join(rest)}")
                    rest = []
                argv = rest
            else:
                break
        if any(re.search(r"\.Invoke\w*$", a) for a in argv):
            ctx.ask("a call through .Invoke: the guard cannot read it")
        for word in argv:
            static = STATIC.match(word)
            if static and static.group(2).lower() == "getenvironmentvariables":
                ctx.deny("this prints the whole environment, secrets included")
            elif static and static.group(1).lower().rsplit(".", 1)[-1] not in SAFE_TYPES:
                ctx.ask(f"the .NET call {static.group(0)}: the guard cannot read it")
        if argv and call and argv[0].startswith("$"):
            ctx.ask("a program named by a variable or an expression: the guard cannot read it")
        if argv and ctx.is_secret(ctx.path(argv[0])):  # a value in brackets: [IO.File]::ReadAllText('.env')
            ctx.deny("this names a secrets file (secret_paths in guard_config.json): secrets are never read or printed")
        argv = argv and translate(ctx, argv)
        if argv or seg["redir"]:
            argv = [re.sub(r"^@(?=\w+$)", "$", a) for a in argv or []]  # @args: the words come from a variable
            out.append({"argv": env + argv, "redir": seg["redir"], "stdin": None})
    return out, inner


def nested(ctx, prog, args):  # the PowerShell text that powershell, pwsh or cmd is given; None when there is none
    if prog == "cmd":
        at = next((k for k, a in enumerate(args) if re.match(r"(?i)//?[ck]", a)), None)
        if at is None:
            return None if args else ctx.ask("a shell that reads its commands from a pipe")
        text = " ".join([re.sub(r"(?i)^//?[ck]", "", args[at])] + args[at + 1:]).strip().replace("^", "")
        return "Get-ChildItem env:" if text.lower() == "set" else re.sub(r"%(\w+)%", r"$\1", text)
    i = 0
    while i < len(args):
        name = args[i].lower().replace("/", "-", 1) if args[i][:1] in "-/" else ""
        if not name:
            return " ".join(args[i:])
        if name in ("-e", "-ec") or name.startswith("-enc"):
            return ctx.ask("an encoded PowerShell command: the guard cannot read it")
        if name == "-command"[:len(name)] and len(name) > 1:
            text = " ".join(args[i + 1:])
            return ctx.ask("a shell that reads its commands from a pipe") if text in ("", "-") else text
        if len(name) > 1 and name == "-file"[:len(name)]:
            return None
        i += 1 if re.match(r"-(no|sta|mta|int|h|\?|l$)", name) else 2
    return ctx.ask("a shell that reads its commands from a pipe")
