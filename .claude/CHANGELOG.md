# Setup changelog

What changed in this setup and why. Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:`.

### 2027-01-02: the design studio

Why: a frontend built by the framework's flows comes out looking generic, and frontend is rare work. So the look is made apart, on demand: a session in a folder of its own designs and builds a prototype, and the project takes the result in through its own flow. Nothing of this is wired into a variant.

What it is: `/design` with three commands (`new`, `restyle`, `check`) on top of two public skills kept as published: `frontend-design` for the way of designing, `unslop-anything` for the diagnosis and the detector. The result is a package (`DESIGN.md`, `HANDOFF.md`, `prototype/`, `screens/`) that goes into `docs/design/<name>/` of a project. taste-skill is a note for landing pages, not a part.

Files: `CLAUDE.md`, `README.md`, `THIRD-PARTY.md`, `.claude/settings.json`, `.claude/skills/design/` (`SKILL.md`, `package.md`, `landing.md`), `.claude/scripts/shot.mjs`, the two copied skills.

Test, on Windows 10 with Node 24 and Chrome:
- `shot.mjs` on a sample page of a header, two sections and a footer: 15 pictures at 375, 768 and 1440 px, exit code 0. Opened and looked at: the phone width lays out as a phone, a part is a picture of its own, the whole page is one picture.
- `shot.mjs` on a page with a bar of 900 px: `NOTE  375: the page is 526 px wider than the screen`, nothing at 1440. With `--dark`: the dark colours of the page. With an address on 127.0.0.1 in place of a file: the same pictures. A file that is not there: exit code 2.
- After every run: no browser process and no profile folder left.
- `detect.js` of the copy with `--platform web --json`: a deliberately sloppy page gives exit code 2 and 9 findings (zoom turned off, the purple gradient, a removed focus ring, a click handler on a div, "Oops", an unbacked claim and others); the clean sample gives exit code 0.
- The studio's own files hold no em or en dash; `settings.json` parses.

Thrown away on the way: a first `shot` that used the browser's own screenshot switch. It could not go narrower than 500 px, and its pictures of a scrolled page came out empty.

Not run: `/design` itself, in a session opened in a clone of this branch. The first real request is that test.
