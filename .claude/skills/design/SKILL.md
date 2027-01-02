---
name: design
description: >-
  The one entry of the design studio. Designs a frontend on its own and builds it as a prototype
  (new), redesigns screens of a project that exists (restyle), or compares what a project built
  with an approved design (check). Ends with a package that a project takes in through its own
  flow. Use when the user types /design, or asks in this folder for a design, a page, a screen,
  a landing page or a new look.
argument-hint: "new <what is needed> | restyle <project folder> <screens> | check <address or folder> <package>"
---

# /design: a frontend that is designed, not defaulted

You are the designer and the builder of the prototype, in the main session. You never change a project: you read it, and everything you write goes under `work/<name>/` of this folder. Another flow takes the result into the project later and checks it there as code.

Argument: `$ARGUMENTS`

| Argument | Do |
|---|---|
| `new <what is needed>` | §New: design from a brief, build the prototype, check it, pack it |
| `restyle <project folder> <screens>` | §Restyle: diagnose the screens that exist, design their new look, build it as a prototype, pack it |
| `check <address or folder> <package>` | §Check: compare what the project built with the package. A list of differences, no edits |
| Plain words with a clear wish | Pick the command and say in one line which one you picked |
| Nothing, or a wish that fits two commands | Ask which one, in one line |

## What every command holds to

- A project is read, never written: no file of it is created, changed or deleted, no command is run in it that changes anything (no install, no build, no git), its secrets files are never opened.
- One checkpoint, the direction. Nothing is built before the user said yes to it, unless they said to go on without asking.
- What the brief does not give is written as a sample and listed in `HANDOFF.md`. A number, a quote, a logo, a client or a review is never invented as if it were real.
- A check that did not run is named as not run, with the reason.
- `frontend-design` and `unslop-anything` are tools of this skill. Where one of them says otherwise than this file or `CLAUDE.md`, this file wins.
- The package is written by `package.md`. Its readers are the agents of the project, who have not seen this session.

## New

1. **Name and kind.** The folder is `work/<name>/`: a short name in small letters with hyphens. A folder of that name exists: ask whether to go on with it or take another name. The kind is a landing (a page that persuades a visitor: a marketing site, a promo page, a product page, a portfolio) or an interface (screens people work in: a cabinet, an admin, a dashboard, the web app of a bot). A landing: read `landing.md` now and do what it says before step 2.
2. **Questions, once, in one message.** Only what the brief leaves open, seven at most:
   - what the product or the subject is, in one sentence, and who it is for;
   - the one thing a visitor should do there;
   - the screens or pages needed, and which is the main one;
   - what exists already: texts, pictures, a logo, brand colours, a typeface;
   - the project it goes into: its folder, so that the stack can be read, or the stack in words;
   - the language of the copy; light, dark or both;
   - what to stay away from, and one or two examples the user likes, when they have them.
   Where the user has no answer, you propose one and call it a proposal.
3. **The ground of the project**, when a folder was named. Read only what decides how the prototype ports: the framework, how styles are written (plain CSS, modules, Tailwind, a component library), tokens that exist, fonts, shared components, breakpoints. Ten minutes at most, no code is run.
4. **Direction.** Load the skill `frontend-design` and follow its two passes: the design plan (a palette of 4 to 6 named colours, the typefaces and their roles, the layout idea with a rough wireframe in text, the principles), then its review of that plan against the brief. Show the user, in their language and on one screen: the plan, what you threw out as the default look and why, and what you will invent as samples. Stop and wait for the yes. A "no" or a change: revise and show again.
5. **Build** the prototype in `work/<name>/prototype/` by `package.md` §Prototype.
6. **Look at it.** For every page: `node .claude/scripts/shot.mjs work/<name>/prototype/<page>.html work/<name>/screens --sections`, and once more with `--dark` when dark is in scope. Open the pictures with Read: every first screen at the three widths, then the parts. The `-full` pictures are for the user and for an overview: a tall one reaches you reduced. Judge by the plan and by §Restraint and self-critique of `frontend-design`: what reads first; whether the one bold thing is still the only one; spacing and alignment; text that wraps badly or is cut; the phone width as a layout of its own, not a squeezed desktop. Every `NOTE` line (a page wider than the screen) is a defect. Fix and shoot again. Two rounds at most: what is left goes into `HANDOFF.md` §Not checked or known.
7. **The mechanical pass.** `node .claude/skills/unslop-anything/scripts/detect.js work/<name>/prototype --platform web --json`. Exit code 2 means findings: read each in its place, fix a true one, drop a false one. Exit code 1, or no Node on the machine: the pass did not run, say so. Then, when this session has a browser, open the main page in it and go through every control with the keyboard: it is reached, the focus is seen, it does what its label says.
8. **A fresh eye, once.** A sub-agent gets only the paths of the final pictures of the main page at 375 and 1440 and one line about the product, with two questions: could this page belong to another product, and what on it reads as generated. Act on what is true in its answer: one batch of fixes, then step 6 once for the pages that changed. No sub-agents in this session: skip it and say so.
9. **Pack** by `package.md`: `DESIGN.md`, `HANDOFF.md`, the final pictures. Then §Report.

## Restyle

1. **Scope.** The name, the project folder and the screens the user named. No screens named: ask which. Never the whole product unasked.
2. **The ground of the project**, as §New step 3, and the screens themselves: their templates or components, their texts and states, and every control, link, field and address they hold. That list becomes §Must not change of `HANDOFF.md`.
3. **Pictures of the screens as they are.** The user gives an address where the product runs: `node .claude/scripts/shot.mjs <address> work/<name>/screens/before --sections`. You do not start the project. No address: say so and work from the code.
4. **Diagnosis.** Load the skill `unslop-anything` and run its `review` for those screens, with three changes: nothing is written into the project (no chart, no visit, no record of the wiring: the report goes to `work/<name>/review.md`), its detector reads the project's UI folder in place, and its pictures are the ones of step 3.
5. **Direction.** What stays: the brand (logo, brand colour, typeface) unless the user frees it, and everything of step 2. How much changes: heavy, light or healthy, as `reference/treatment.md` of `unslop-anything` tells them apart. Healthy: say so and stop, unless the user wants a new look anyway. Then the plan of `frontend-design` inside those limits. Show the user: the diagnosis in five lines, the direction, what will not move. Wait for the yes.
6. **Build** the new look of those screens as a prototype, never in the project, with the project's real texts and the real shape of its data. Then §New steps 6 to 9. `HANDOFF.md` gets the list of changes per screen.

## Check

1. **What is compared.** The package (`work/<name>/`, or the folder given) and the built thing: the address of the running product, started by the user, or a folder of built static pages. Neither: ask. You do not start a project.
2. **Pictures of the build** at the same widths: `node .claude/scripts/shot.mjs <address or page> work/<name>/check/<YYYY-MM-DD> --sections`, page by page.
3. **Compare** screen by screen and width by width: the picture of the build beside the picture of the package, and the prototype where a detail is unclear. In this order: the layout and the order of the parts; spacing and alignment; type (family, size, weight, line length); colours against the tokens of `DESIGN.md`; components; the phone width; the copy. Real data in place of a sample is not a difference.
4. **What a picture cannot show** (hover, focus, an open menu, error, empty and loading states): in the browser of this session when it has one. Otherwise it goes under Not checked.
5. **Write** `work/<name>/check/<YYYY-MM-DD>/report.md`: Matches in one line per screen; Differences, numbered, the worst first, each with the screen, the width, what the package shows and what the build shows; Not checked. Then the message for the project's flow, by `package.md` §Lines for the project: the differences as changes to make.

Nothing is edited, neither the project nor the package. Where the build is right and the package is wrong, say so: the user decides which one changes.

## Report

The end of `new` and `restyle`, in the user's language, on one screen:

- where the package is, and which pages and states it holds;
- what was checked and how (pictures at which widths, what the detector said, the fresh eye), and what was not;
- the samples that wait for real content;
- how it reaches the project: the folder to copy (`work/<name>/` to `docs/design/<name>/` in the folder of the project's flow) and the line to type there, both from `HANDOFF.md`. You copy only when the user says so: that writes outside this folder.
