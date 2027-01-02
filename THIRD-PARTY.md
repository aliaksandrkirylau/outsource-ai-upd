# Work of others in this folder

| Skill | Source | Version | Licence | Taken | Changes |
|---|---|---|---|---|---|
| `.claude/skills/frontend-design/` | github.com/anthropics/skills, folder `skills/frontend-design` | Commit `719bc4d` of 2026-12-22 | Apache 2.0, `LICENSE.txt` in the folder | 2027-01-02 | None |
| `.claude/skills/unslop-anything/` | github.com/erkamyaman/unslop-anything, folder `skills/unslop-anything` | 4.1.0, commit `1187376` of 2027-01-01 | MIT, `LICENSE` in the folder | 2027-01-02 | None. `LICENSE` is the file from the top of that repository |

The copies are kept as published, dashes and all: the house rule on dashes holds for the studio's own files only.

## Not taken

| What | Why |
|---|---|
| github.com/Leonxlnx/taste-skill | Kept as a note for landing pages: `.claude/skills/design/landing.md` |
| github.com/voltagent/awesome-design-md | Only the idea of one `DESIGN.md` with tokens and rules. No file and no text of it is here |

## What the copied scripts do

Read on 2027-01-02, not run as a proof: `detect.js`, `record.js` and `hook.js` of `unslop-anything` load only `fs`, `path`, `url`, `os` and `crypto` and their own `detect.js`. No network call and no child process was found in them. `dom-probe.js` is meant to run inside a page. The hook is not installed here.

## A newer version

Only when the user asks.

1. Take the folder of the skill from a named commit or release of its source, whole, into the same place.
2. For `unslop-anything`, repeat the look at its scripts: `grep -o -E "require\([\"'][^\"']+[\"']\)" .claude/skills/unslop-anything/scripts/*.js | sort | uniq -c`, and a search for `child_process`, `fetch(`, `http`. Anything new: show the user before the skill is used.
3. Read the changes of its `SKILL.md`: a new step that writes into a project or installs something is overruled by `CLAUDE.md`, and worth a line in `.claude/skills/design/SKILL.md` when `/design` relies on that step.
4. Bring the row above up to date and add an entry to `.claude/CHANGELOG.md`.
