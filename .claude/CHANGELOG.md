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

### 2027-01-02: the first real runs, and what they changed

Why: `/design new` and `/design restyle` ran for the first time, each in a session of its own opened in a clone of this branch, side by side. Both went through steps 1 to 8 without a permission prompt and were cut at step 9 by the usage limit. The owner then named the first real job: an interface used on a large monitor, behind a sign-in, where the complaint is how the screens are arranged. The setup had no answer to three of these: a cut run, a signed-in screen, and the arrangement of screens.

What changed:
- `/design` §How it is used: for an interface, who uses it and for what, two or three structures weighed, one chosen, written to `ux.md` before the look. Parts the product cannot serve yet are marked `data-needs` and listed in `HANDOFF.md` §Needs from the project.
- `/design` §Pictures: which widths (1920 for a product used on a large screen), which pictures are opened in a round, the `NOTE` lines, a screen behind a sign-in, the server for the keyboard pass.
- `/design` §A run that was cut short: the notes `working/run.md` after every step, and a new session that goes on from them. `DESIGN.md` and `HANDOFF.md` are written at step 9 from the final prototype: in the trial they were written early and fell behind the last fixes.
- Rounds: two in step 6, one batch each for steps 7 and 8. The fresh eye gets three named pictures. The review of `unslop-anything` inside a restyle: what of it is left out.
- `package.md`: `working/` is never copied to a project; names of state pages with a part; breakpoints as numbers; rows of data as one sample; `HANDOFF.md` §Removed.
- `shot.mjs`: `--cookies`; the name of a picture from an address without `.html`; a `NOTE` when the address answered with an error code; scrolling without animation (a page with smooth scrolling was shot on its way up); a last line `Done:`; the heights for 1280 and 1920.
- `serve.mjs` and `.claude/launch.json`: both trial sessions had to write a server of their own to open a prototype with its scripts in a browser.
- `CLAUDE.md`: a font may be linked, its files are saved only with the user's yes.

Files: `.claude/skills/design/` (`SKILL.md`, `package.md`, `landing.md`), `.claude/scripts/shot.mjs`, `.claude/scripts/serve.mjs`, `.claude/launch.json`, `.claude/settings.json`, `CLAUDE.md`, `README.md`.

Test:
- The two runs, looked at by a third session. `new`: a landing for a rehearsal studio, six pages with states, the detector clean, the keyboard pass done in a browser. `restyle`: a deliberately generic shop admin (49 findings of the detector) to eleven pages, the detector clean; the checksums of the project's four files were the same before and after. The first screens of both at 1440 px were opened: each is built around its subject (the timetable of free slots; the date an order has to ship by) and neither repeats the look it started from.
- Not finished in those runs: the documents of step 9 (`HANDOFF.md` of the restyle was not written, both `DESIGN.md` are behind the prototypes). `/design check` has not run.
- `shot.mjs` after the changes: an address with the cookie of a test sign-in gives the signed-in page, without it the `NOTE` about code 404; a page with smooth scrolling gives its top as the first screen; a dead port gives `FAILED` and exit code 1. `serve.mjs`: 200 for a page, 404 for a missing one and for a path above the folder, exit code 2 for a missing folder.
- The new sections of `/design` (`ux.md`, the notes of a run, going on after a cut) have not run yet: the first real job is their test.

### 2027-01-02: the first real job, and the end of the two trial runs

Why: `/design restyle` ran on a real product (a personal web app, four screens, used on a large monitor, behind a sign-in) and went through all nine steps in one session, with the new sections in use. The two trial runs were continued after the usage limit came back and finished their packages. All three sessions left remarks on the procedure.

What changed:
- `/design` step 3 (the ground of the project): the project's own tests of its styles and markup are read, and what they demand is a rule for the prototype. In the real job such a test decided half of the choices of style.
- `package.md`: where a rule of the package and a rule of the project disagree, the project's rule wins and `HANDOFF.md` names the difference.
- `/design` §Pictures: a `-full` picture shows a part that stays in place only at its top (the fresh eye took that for a defect); parts of an interface get `id` and `data-shot` to be shot by `--sections`.
- `/design` step 6: what is opened after a batch of fixes in the shared styles.
- `/design` step 8: an interface shows the fresh eye its two main screens and no `-full` picture.
- `package.md`: a loading state takes the room of the loaded part; a message about an action covers no control; the copy follows the habits of its language.

Files: `.claude/skills/design/SKILL.md`, `.claude/skills/design/package.md`.

Test:
- The real job: `ux.md` with three structures weighed, twelve pages, pictures at four widths with a cookie of the test sign-in, the notes of the run after every step, the detector clean, the keyboard pass through `serve.mjs`, both documents written at step 9. No permission prompt. A third session opened the list and the card at 1920 px: the screen is used whole, the sections are a side list on both screens, every action of the card is in one panel.
- The two trial runs: both packages complete (`HANDOFF.md` and `DESIGN.md` brought up to the prototypes).
- Still not run: going on with a run that was cut (no run was cut after the notes existed), and `/design check`.

### 2027-01-02: the first comparison of a build with its package

Why: the procedure of `/design check` ran for the first time, on the real job: the build of the project on a test server against the package. It found the build in line with the package, one defect both share, and one place where the package contradicts itself. Most of what it found in the styles came from comparing text, which the procedure did not ask for.

What changed in `/design` §Check: the text of the pages is compared before the pictures (markup, styles, the rows of §Must not change and §Needs from the project); a shift of one pixel and a record that lacks what the sample shows are no differences; `DESIGN.md` is the contract where the package disagrees with itself; states that need a sent form are produced only on a test address with test data; the message for the project lists only changes to the build.

Files: `.claude/skills/design/SKILL.md`.

Test: the comparison was run by a sub-agent that followed §Check from the file, because a session could not be started in the studio folder at that moment: 146 pictures of nine pages at four widths with the cookie of a test sign-in, no failure, three small differences and one shared defect reported. `/design check` as a command of a session opened in the studio has not run yet. Going on with a cut run has not run either.
