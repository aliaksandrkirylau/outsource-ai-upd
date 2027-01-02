# Design studio

A Claude Code setup you open when a frontend has to look good. A session in this folder designs an interface and builds it as a prototype. Your project takes the result in afterwards, through its own flow, and checks it there as code.

It is an add-on beside the variants of `outsource-ai-upd` and no part of them: it lives on the branch `addon/design`, knows nothing of a project until you name one, and never writes into a project.

## Set it up

1. `git clone -b addon/design --single-branch <this repository> <folder>`. Keep its `.git`: `git pull` brings later versions.
2. The folder stands on its own: not inside a project and not inside a folder of the framework. Claude Code also reads the `CLAUDE.md` of every folder above the one it is opened in.
3. Open the folder in Claude Code.

| Needed on the machine | For | Without it |
|---|---|---|
| Node 18 or newer | The pictures and the detector | The run says that these checks did not happen |
| Chrome, Edge or Chromium | The pictures | The same; `CHROME_PATH` names a browser in an unusual place |

## Use it

```text
/design new a booking page for a two-room recording studio, the visitor should book a slot from a phone
/design restyle D:\projects\shop-bot the orders list and the order card
/design check http://127.0.0.1:8000/orders work/shop-orders
```

| Command | What you do | What you get |
|---|---|---|
| `new` | Answer the questions once, say yes to the direction (palette, typefaces, layout) | A prototype in HTML and CSS with its states, checked at three widths, and the package |
| `restyle` | Name the project folder and the screens; give an address when the product runs | The diagnosis of those screens, then the same as `new`. The project is only read |
| `check` | Start your product and give its address, after the project built the screens | Pictures of the build, a list of differences to the package, and the text to paste into the project's flow |

## What comes out

Everything lands in `work/<name>/` and stays on this machine.

| File | What |
|---|---|
| `DESIGN.md` | The style contract: colours, type, spacing, components, rules |
| `HANDOFF.md` | What to build, what is a sample, how to port, what was not checked |
| `prototype/` | The pages; they open straight from the folder |
| `screens/` | Reference pictures at 375, 768 and 1440 px |

## Into a project

1. Copy `work/<name>/` to `docs/design/<name>/` in the folder of the project's flow. The agents of the framework may read `docs/` and may not edit it.
2. Type the line that `HANDOFF.md` ends with:

| Where | What you type |
|---|---|
| Personal variant, before the build | The paragraph for the spec goes into the spec, then `/build` as usual |
| Personal variant, finished project | `/build change <the line>` |
| Existing project | `/task <the line>` |

The project's flow ports the pages into the real stack, wires the data and runs its own checks. It does not judge the look: for that, come back here with `/design check`.

## Landing pages

For a landing `/design` tells you once that taste-skill is likely to do better and asks whether to add it. Nothing is downloaded without your yes. The how and the limits: `.claude/skills/design/landing.md`.

## What it does not do

- It does not change a project, start a project, commit, push or deploy.
- It does not measure speed, and it does not replace the tests of the project.
- It does not invent content: what you did not give is a marked sample.

## The copied skills

`frontend-design` (Anthropic, Apache 2.0) and `unslop-anything` (Erkam Yaman, MIT) are in `.claude/skills/` as they were published. Versions, licences and how to bring in a newer one: `THIRD-PARTY.md`.
