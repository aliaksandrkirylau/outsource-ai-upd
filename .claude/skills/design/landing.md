# Landing pages: the note on taste-skill

Read at §New step 1 of `/design` when the request is a landing: a marketing site, a promo page, a product page, a portfolio. Not for screens people work in.

## Why there is a note

`taste-skill` (github.com/Leonxlnx/taste-skill, MIT) is built for exactly such pages: it deals one direction out of a library of layouts, fits the type to the real words and checks the page in a browser at five widths. By the examples it publishes it is stronger on landings than general rules are. That was read from its repository on 2027-01-02 and has not been measured here.

It is not a part of the studio: it brings a process of its own and dozens of scripts, needs Node 22 or newer with Chrome or Edge, and changes fast.

## What to do

1. Look whether it is there: `.claude/skills/design-taste-frontend/SKILL.md`.
2. **It is there.** Use it in place of `frontend-design` for the direction and the build (§New steps 4 and 5). Run its scripts from `work/<name>/`, so that its `.taste-skill/` folders land there. Everything else of `/design` holds: the questions, the one checkpoint, a project is never written, `package.md`, the report.
3. **It is not there.** Tell the user once, with the questions of step 2 or, when there are none, before the direction, in their language and in three lines at most: that for a landing taste-skill is likely to give a stronger result, what it needs (Node 22 or newer, Chrome or Edge, about 1 MB), and the choice between adding it now (§Adding it) and going on with `frontend-design`. Do what they choose. Never add it without their yes, and do not bring it up again in the same session.

## Adding it

Only after the user's yes. Each download is theirs to approve.

1. Take the compact package of a pinned release, not the full clone: the clone is over 100 MB and registers a Stop hook, the compact package has neither. `https://github.com/Leonxlnx/taste-skill/releases/download/v2.6.0/design-taste-frontend-2.6.0.zip`, with `SHA256SUMS.txt` beside it. When a newer release is out, ask the user which one to pin.
2. Compare the SHA-256 of the file with that list. They differ: stop.
3. Unpack it into `.claude/skills/design-taste-frontend/`. Before the first run read its `SKILL.md` and the `SECURITY.md` of its repository: what its scripts start and what they write.
4. Add a row to `THIRD-PARTY.md` (source, version, licence, date) and an entry to `.claude/CHANGELOG.md`.
5. Its description claims every frontend task. `/design` names the skill to load in each command, which keeps it to landings. When it comes up on an interface all the same, put `disable-model-invocation: true` into the front matter of its `SKILL.md` and write that change into `THIRD-PARTY.md`.

## Limits

- One of the two shapes a page, taste-skill or `frontend-design`, never both: two processes on one page work against each other.
- Its rule of at least eight sections is for a full landing. The scope of the brief wins.
- `unslop-anything` stays the mechanical pass after the build in both cases.
