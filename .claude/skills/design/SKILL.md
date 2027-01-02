---
name: design
description: >-
  The one entry of the design studio. Designs a frontend on its own and builds it as a prototype
  (new), redesigns screens of a project that exists (restyle), compares what a project built
  with an approved design (check), or goes on with a run that was cut short. Ends with a package
  that a project takes in through its own flow. Use when the user types /design, or asks in this
  folder for a design, a page, a screen, a landing page or a new look.
argument-hint: "new <what is needed> | restyle <project folder> <screens> | check <address or folder> <package> | <name of a run to go on with>"
---

# /design: a frontend that is designed, not defaulted

You are the designer and the builder of the prototype, in the main session. You never change a project: you read it, and everything you write goes under `work/<name>/` of this folder. Another flow takes the result into the project later and checks it there as code.

Argument: `$ARGUMENTS`

| Argument | Do |
|---|---|
| `new <what is needed>` | §New: design from a brief, build the prototype, check it, pack it |
| `restyle <project folder> <screens>` | §Restyle: diagnose the screens that exist, design their new look, build it as a prototype, pack it |
| `check <address or folder> <package>` | §Check: compare what the project built with the package. A list of differences, no edits |
| The name of a folder under `work/` that holds `working/run.md` | §A run that was cut short |
| Plain words with a clear wish | Pick the command and say in one line which one you picked |
| Nothing, or a wish that fits two commands | Ask which one, in one line |

## What every command holds to

- A project is read, never written: no file of it is created, changed or deleted, no command is run in it that changes anything (no install, no build, no git), its secrets files are never opened.
- One checkpoint, the direction. Nothing is built before the user said yes to it, unless they said to go on without asking.
- What the brief does not give is written as a sample and listed in `HANDOFF.md`. A number, a quote, a logo, a client or a review is never invented as if it were real.
- A check that did not run is named as not run, with the reason.
- `frontend-design` and `unslop-anything` are tools of this skill. Where one of them says otherwise than this file or `CLAUDE.md`, this file wins.
- The package is written by `package.md`. Its readers are the agents of the project, who have not seen this session.
- Working files (the notes of the run, logs, cookies, helper scripts) go to `work/<name>/working/` and are no part of the package.
- The notes of the run: `work/<name>/working/run.md`, one line after every step: the step, what was done and decided, what is left. A run can end at any moment (a limit, a crash), and a new session goes on from these notes.

## Pictures

`node .claude/scripts/shot.mjs <page or address> <folder> --sections` takes them; the head of that file says the rest.

- Widths: 375, 768 and 1440. A product used mostly on a large screen: `--widths 375,768,1440,1920`, and the large ones are judged first. Mostly on a phone: the phone first. A phone picture has double density: 750 px wide.
- The output ends with a `Done:` line that counts pictures, notes and failures. Every line that starts with `NOTE` or `FAILED` is read. "Wider than the screen" is a defect of the page. "The address answered" with a code means the pictures show an error page and not the screen: set the address or the sign-in right and shoot again.
- Taking pictures is cheap and reading them is not. In one round open: the first screen of every main page at every width; a part where the first screen, the plan or a fix points at it; a state page at the main width, and at the phone only when the state changes the layout. The `-full` pictures are for the user: open one at the main width at most, and never the one of the phone. A `-full` picture is one tall capture: a part that stays in place while the page scrolls (a side column, a bar) shows only at its top. That is the picture, not a defect of the page.
- `--sections` shoots the parts that have an `id` and are a `section`, an `article`, a `footer`, or carry `data-shot`. The parts of an interface seldom are sections: give the ones worth a picture an `id` and `data-shot`.
- A screen behind a sign-in, on a local or test address only: sign in with a request, as the test account of the project (its fixtures or seed data) or one the user gave for this. Write the cookie as `name=value` into `work/<name>/working/cookies.txt` and pass `--cookies` with that file. The cookie and the password are never printed and never go into the package. A live address: only with a cookie file the user made; you type no real password.
- A page that needs its scripts or the network in the browser of the session (the keyboard pass): `node .claude/scripts/serve.mjs work` in the background serves `work/` on `http://127.0.0.1:4173/`, and is stopped by its process id at the end. In the desktop app the same server starts as `prototypes`.

## How it is used

For an interface, before the look. One page, `work/<name>/ux.md`:

1. **Who and what for.** Who uses it, on which screen, how often. The jobs, the most frequent first: from the brief, and for a product that exists from its routes, actions and data, and from what the user said is in the way.
2. **Objects and actions.** What the user works with, what is done to each, and what has to be within reach on every visit.
3. **Structures.** Two or three that differ for real (a list with the chosen item beside it against a page per item; a side list of sections against tabs against filters), each judged by the jobs: steps to the frequent job, what is seen at the main width without scrolling, how it holds ten times the data, what it does at the other widths.
4. **The choice**, with the reason, and what was dropped. Where the session can read the web: how two or three known products of that kind solve the same job, and what was taken from them. A pattern is taken, never a layout, a picture or a text.

Rules of thumb: the main width is used, with no narrow column in the middle of a wide screen unless it is text to read; the frequent action is one step away and in the same place on every screen; a text that explains the interface is a sign that the interface should change; a list that grows gets search, filters and the keyboard before it gets pages.

What the structure needs and the product does not have (an action, a field, a count) enters the prototype only when the user opened that scope. Each such part is marked `data-needs` and listed in `HANDOFF.md` §Needs from the project.

## New

1. **Name and kind.** The folder is `work/<name>/`: a short name in small letters with hyphens. A folder of that name exists: with `working/run.md` in it, §A run that was cut short; otherwise ask whether to go on with it or take another name. The kind is a landing (a page that persuades a visitor: a marketing site, a promo page, a product page, a portfolio) or an interface (screens people work in: a cabinet, an admin, a dashboard, the web app of a bot). A landing: read `landing.md` now and do what it says before the direction.
2. **Questions, once, in one message.** Only what the brief leaves open, seven at most:
   - what the product or the subject is, in one sentence, and who it is for;
   - the one thing a visitor should do there;
   - the screens or pages needed, and which is the main one;
   - what exists already: texts, pictures, a logo, brand colours, a typeface;
   - the project it goes into: its folder, so that the stack can be read, or the stack in words;
   - the language of the copy; light, dark or both; the screen it is mostly used on;
   - what to stay away from, and one or two examples the user likes, when they have them.
   Where the user has no answer, you propose one and call it a proposal.
3. **The ground of the project**, when a folder was named. Read only what decides how the prototype ports: the framework, how styles are written (plain CSS, modules, Tailwind, a component library), tokens that exist, fonts, shared components, breakpoints, and the tests the project has for its styles and markup (a limit on the size of the style file, allowed sizes and colours, texts and hooks a test looks for). What such a test demands is a rule for the prototype. Ten minutes at most, no code is run.
4. **Direction.** An interface: §How it is used first; the structure it chose is the layout idea of the plan. Then load the skill `frontend-design` and follow its two passes: the design plan (a palette of 4 to 6 named colours, the typefaces and their roles, the layout idea with a rough wireframe in text, the principles), then its review of that plan against the brief. Show the user, in their language and on one screen: for an interface the structure and why it won, the plan, what you threw out as the default look and why, and what you will invent as samples. Stop and wait for the yes. A "no" or a change: revise and show again.
5. **Build** the prototype in `work/<name>/prototype/` by `package.md` §Prototype.
6. **Look at it.** For every page, by §Pictures: `node .claude/scripts/shot.mjs work/<name>/prototype/<page>.html work/<name>/screens --sections`, and once more with `--dark` when dark is in scope. Judge by the plan and by §Restraint and self-critique of `frontend-design`: what reads first; whether the one bold thing is still the only one; spacing and alignment; text that wraps badly or is cut; the phone width as a layout of its own, not a squeezed desktop; the widest picture as a layout of its own too, not a narrow page in an empty screen; for an interface, the jobs of `ux.md` walked through on the pictures. Fix and shoot again. Two rounds of fixes at most in this step. Steps 7 and 8 may each add one batch of fixes, and the pages a batch touched are shot and looked at once more. A batch in the shared styles touches every page: all are shot and their `Done:` lines read, and the main page and the one or two pages the fix was made for are opened. What is left after that goes into `HANDOFF.md` §Not checked or known.
7. **The mechanical pass.** `node .claude/skills/unslop-anything/scripts/detect.js work/<name>/prototype --platform web --json`. Exit code 2 means findings: read each in its place, fix a true one, drop a false one. Exit code 1, or no Node on the machine: the pass did not run, say so. Then, when this session has a browser, open the main page in it (§Pictures, the last point) and go through every control with the keyboard: it is reached, the focus is seen, it does what its label says.
8. **A fresh eye, once.** A sub-agent gets only the paths of three final pictures and one line about the product. A landing: the main page, its first screen at 375, its first screen and the whole page at the main width. An interface: the first screens of its two main screens at the main width and the first screen of the main one at 375, and no `-full` picture. It gets them with two questions: could this page belong to another product, and what on it reads as generated. Act on what is true in its answer and say which remarks you did not take and why. No sub-agents in this session: skip it and say so.
9. **Pack** by `package.md`. `DESIGN.md` and `HANDOFF.md` are written now, from the prototype as it stands after the last fix; a draft from an earlier step is brought up to date against the prototype, part by part. The main page is shot once at the edges (`--widths 360,1920`). Then §Report.

## Restyle

1. **Scope.** The name, the project folder and the screens the user named. No screens named: ask which. Never the whole product unasked.
2. **The ground of the project**, as §New step 3, and the screens themselves: their templates or components, their texts and states, and every control, link, field and address they hold. That list becomes §Must not change of `HANDOFF.md`.
3. **Pictures of the screens as they are**, by §Pictures. The user gives an address where the product runs: `node .claude/scripts/shot.mjs <address> work/<name>/screens/before`. Old screens seldom give their parts an `id`, so `--sections` adds pictures only where they do. You do not start the project. No address: say so and work from the code.
4. **Diagnosis.** Load the skill `unslop-anything` and run its `review` for those screens, with these changes: nothing is written into the project, so its chart, its visit and its record of the wiring (`record.js`) are left out, and the list of step 2 stands in for that record; the report goes to `work/<name>/review.md`; its detector reads the project's UI folder in place; its pictures are the ones of step 3, at the widths of §Pictures; the dark theme and the enlarged text are looked at only when they are in scope.
5. **Direction.** What stays: the brand (logo, brand colour, typeface) unless the user frees it, and everything of step 2. How much changes: heavy, light or healthy, as `reference/treatment.md` of `unslop-anything` tells them apart. Healthy: say so and stop, unless the user wants a new look anyway. An interface: §How it is used, with the diagnosis and the user's own complaints as its "what is in the way"; the structure of the screens may change, what they can do may not shrink. Then the plan of `frontend-design` inside those limits. Show the user: the diagnosis in five lines, the structure and the direction, what will not move and what goes away. Wait for the yes.
6. **Build** the new look of those screens as a prototype, never in the project, with the project's real texts and the real shape of its data. Then §New steps 6 to 9. `HANDOFF.md` gets the list of changes per screen and §Removed.

## Check

1. **What is compared.** The package (`work/<name>/`, or the folder given) and the built thing: the address of the running product, started by the user, or a folder of built static pages. Neither: ask. You do not start a project.
2. **The text of the pages first**, where the build can be fetched. The markup of each page beside the page of the same name in the prototype, leaving out `data-component`, `data-sample`, `data-needs` and the values that change with every request; the styles of the build beside `tokens.css` and `site.css`; and every row of §Must not change and §Needs from the project of `HANDOFF.md` looked up in the markup. A changed rule or a missing hook shows here and in no picture. Pages are fetched, no form is sent.
3. **Pictures of the build** at the widths of the package, by §Pictures: `node .claude/scripts/shot.mjs <address or page> work/<name>/check/<YYYY-MM-DD> --sections`, page by page, each under the name its picture has in the package (`--name`).
4. **Compare** screen by screen and width by width: the picture of the build beside the picture of the package, and the prototype where a detail is unclear. In this order: the layout and the order of the parts; spacing and alignment; type (family, size, weight, line length); colours against the tokens of `DESIGN.md`; components; the phone width; the copy. Real data in place of a sample is not a difference, and neither is a shift of one pixel between two pictures. A record of the build may lack what the sample shows (no address, no text), and a part then does not appear: take the record that fits the sample, or put that part under Not checked. Where the package disagrees with itself (the prototype against `DESIGN.md`), `DESIGN.md` is the contract, and the point is listed as a correction of the package.
5. **What a picture cannot show** (hover, focus, an open menu, error, empty and loading states): in the browser of this session when it has one and can be signed in there as §Pictures allows. A state that comes only after a form was sent (the error of a form, a notice) is produced only on a local or test address with test data, and never by deleting or changing a record the user did not name. Everything else of this kind goes under Not checked.
6. **Write** `work/<name>/check/<YYYY-MM-DD>/report.md`: Matches in one line per screen; Differences, numbered, the worst first, each with the screen, the width, what the package shows and what the build shows; Not checked. Then the message for the project's flow, by `package.md` §Lines for the project: the differences as changes to make.

Nothing is edited, neither the project nor the package. Where the build is right and the package is wrong, say so: the user decides which one changes. The message for the project's flow lists only changes to the build; corrections of the package are listed apart, for the user.

## A run that was cut short

`work/<name>/working/run.md` is there and does not end with the line of the report. Read it, then `ux.md`, the prototype and the documents that exist, and open the first screens of the main page to see where it stands. Say in one line where you pick up, and go on from the first step the notes do not show as finished. Nothing finished is done again, and no picture is opened that the notes say was looked at after the last fix.

## Report

The end of `new` and `restyle`, in the user's language, on one screen:

- where the package is, and which pages and states it holds;
- what was checked and how (pictures at which widths and which of them were opened, what the detector said, the keyboard pass, the fresh eye), and what was not;
- the samples that wait for real content, and what the screens need from the project;
- how it reaches the project: the folder to copy (`work/<name>/` without `working/`, to `docs/design/<name>/` in the folder of the project's flow) and the line to type there, both from `HANDOFF.md`. You copy only when the user says so: that writes outside this folder.

The last line of `working/run.md` is then `report: done`.
