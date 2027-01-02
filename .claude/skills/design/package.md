# The package

What `/design` leaves in `work/<name>/` and a project takes in. Its readers are the agents of the project: they have not seen the design session, and they port what they find here.

| Path | What |
|---|---|
| `DESIGN.md` | The style contract: tokens and rules. It outlives the task: later UI work in the project follows it too |
| `HANDOFF.md` | What to build, what is a sample, how to port, what was not checked, the line for the project's flow |
| `prototype/` | The reference: pages in HTML and CSS that open straight from the folder, no build step |
| `screens/` | Reference pictures. `<page>-<width>.png` is the first screen, `-full` the whole page, `-<id>` one part; `before/` holds the old look of a restyle |
| `ux.md` | An interface only: who uses it and for what, the structures that were weighed, the one chosen and why |
| `review.md` | Restyle only: the diagnosis of the screens as they were |
| `check/<YYYY-MM-DD>/` | After `/design check`: pictures of the build and `report.md` |
| `working/` | Not a part of the package and never copied to a project: the notes of the run, logs, cookies, helper scripts |

## Prototype

- **Pages.** `prototype/<page>.html`, one per screen. A state that needs a picture of its own is a page of its own, the whole page in that state: `<page>--empty.html`, `<page>--error.html`, `<page>--loading.html`. A page with two parts that have states names the part: `<page>--form-error.html`, `<page>--list-empty.html`.
- **Styles.** `prototype/styles/tokens.css` holds every token as a custom property (colours, type scale, spacing, radii, shadows) and nothing else. `prototype/styles/site.css` holds the rest and takes every colour, size and distance from a token. The project copies `tokens.css` whole. A breakpoint cannot be a custom property: it stands as a number in `site.css`, at the width where this content breaks, and `DESIGN.md` lists the real ones.
- **The project's own way.** Styles are written the way the project writes them when that needs no build step. Where a rule of this file and a rule of the project disagree (a test of the project wants font sizes in px, this file wants them from tokens), the project's rule wins and `HANDOFF.md` §Port names the difference. Otherwise plain CSS, and `HANDOFF.md` §Port says how the tokens map (the theme of Tailwind or of a component library).
- **Marks for the port.** Every part a coder would make a component of carries `data-component="<name>"`. Every section of a page has an `id`: the pictures are named by it. A part the product cannot serve yet (a new action, a field, a count) carries `data-needs="<what>"` and a row in `HANDOFF.md`.
- **Scripts** only for what shows a behaviour (a menu that opens, a tab, the message of a field): plain JavaScript in `prototype/scripts/`, no framework, no package, nothing loaded from another host but fonts.
- **Content.** The real texts, in the language of the product, and the real names of things, set by the habits of that language (in Russian a one-letter word is tied to the next one with a non-breaking space). A sample (a name, a number, a picture) carries `data-sample` in the markup and a row in `HANDOFF.md`. The rows of data a screen of a product lists are samples as a whole: one `data-sample` on the list and one row in `HANDOFF.md`.
- **Pictures.** The user's own. Where there is none: a plain block with its size and a word for what belongs there. No stock photo stands in for the product and no logo is invented.
- **Fonts.** An open licence only (OFL, Apache 2.0), or a system stack. Family, source and licence go into `HANDOFF.md`. The prototype may load a font from its host; the project hosts it itself.
- **States.** For every screen that loads or lists data: empty, loading, error, and long content (a long name, many rows). For every form: the error of a field and the success. A landing has states only where it loads or sends something. A loading state takes the room of the loaded part, so that nothing jumps when the data comes. A message about an action stands beside what was pressed or in a place kept for it, and covers no control.

The floor every page meets, without a word about it on the page:

| What | Measure |
|---|---|
| Widths | From 360 px to 1920 px, no sideways scroll; an interface uses the width it is given |
| Keyboard | Every control is reached, the focus is seen |
| Contrast | Text at least 4.5 to 1, large text 3 to 1 |
| Motion | `prefers-reduced-motion` is respected |
| Controls | Real `button`, `a`, `input` and `label`; at least 44 px to touch at the phone width |
| Images | `alt`, `width` and `height` |

## DESIGN.md

The front matter repeats `tokens.css` by name, so that one can be checked against the other. The sections say what the tokens cannot.

```markdown
---
name: <product or page>
description: <two sentences: the look in words, and what it grows from in the subject>
colors:
  ink: "#......"
  paper: "#......"
  accent: "#......"
typography:
  display: { family: "...", weight: 600, size: "clamp(...)", line: 1.05 }
  body: { family: "...", weight: 400, size: "1rem", line: 1.55 }
spacing: [4, 8, 12, 16, 24, 32, 48, 72]
radius: { control: "6px", surface: "12px" }
breakpoints: { phone: "up to 599px", tablet: "600 to 1023px", desktop: "from 1024px" }
---

# <name>: design

## 1. Idea
The subject, the audience, the one job of the page, and the one bold thing of this design.

## 2. Colour
Each colour with its role: where it is used and where never.

## 3. Type
Families and their roles, the scale, line lengths, how headings are set.

## 4. Layout
The grid, the rhythm of distances, alignment, how a page is ordered.

## 5. Components
Each with its states (rest, hover, focus, pressed, disabled, error) and the name it has in `data-component`.

## 6. States and copy
Empty, loading, error: what is shown and how it is worded. The voice of the copy, with two examples.

## 7. Motion
What moves, when, how long. What never moves.

## 8. Do and do not
The guardrails, and the default looks this design stays away from.

## 9. Phone and tablet
What changes at each width: order, navigation, sizes.
```

## HANDOFF.md

```markdown
# <name>: handoff

For: <the project and its stack>. Made: <YYYY-MM-DD>. Kind: new | restyle.

## Screens
| Screen | File in `prototype/` | States in the package | Pictures in `screens/` |

## Behaviour
What each control does, screen by screen: what opens, what is sent, where it leads, what the user sees afterwards.

## Samples to replace
| Where | Sample | What belongs there |

## Fonts and assets
| What | Source | Licence | The project has to |

## Port
The stack the prototype was written for. `tokens.css` is copied whole. How the tokens map to the project's way of styling. The components by their `data-component` names and which of them the project has already.

## Must not change
Restyle only: every control, link, field, address and test id that was there before and is there still.

## Removed
Restyle only: what the old screens showed and the new ones do not, each with the reason (the user's word, or the point of the diagnosis).

## Needs from the project
Only when the user opened that scope: what the screens show or do that the product cannot serve yet.
| Where (`data-needs`) | What is needed | What the product has for it already | Without it the screen |

## Not checked or known
What no picture and no pass covered, and defects that were left, each with its reason.

## Line for the project
The text of §Lines for the project, filled in.
```

## Lines for the project

The package is copied, without `working/`, to `docs/design/<name>/` in the folder of the project's flow. The framework's agents may read `docs/` and may not edit it, so the reference stays as it was approved.

| Where | What the user does |
|---|---|
| Personal variant, before the build | Adds the paragraph §In a spec to the spec, then `/build docs/<spec>.md <repository link>` as usual |
| Personal variant, finished project | Types `/build change ` and the sentences of §As a task |
| Existing project | Types `/task ` and the sentences of §As a task |
| Another flow, or by hand | Gives the sentences of §As a task to whoever builds |
| After `/design check` | Types `/task ` or `/build change ` and the numbered differences of the report, each as a change to make, with the first sentence of §As a task in front |

### In a spec

```markdown
## Design
The look of the interface is given by the package in `docs/design/<name>/`. `DESIGN.md` is the style contract, `prototype/` the reference markup and styles, `screens/` the reference pictures, `HANDOFF.md` says what is a sample and how to port. Build the screens to match the package and copy `prototype/styles/tokens.css` whole. Do not restyle and do not add a look of your own. A screen the package does not show is composed from its tokens and components.
```

### As a task

```text
Take the design package docs/design/<name>/ into the product. Build <the screens> to match its prototype and its pictures: DESIGN.md is the style contract, prototype/styles/tokens.css is copied whole, HANDOFF.md says how to port and what must not change. Wire the screens to the real data; every sample listed in HANDOFF.md gives way to real content. Do not restyle and do not add a look of your own.
```

A package with rows in §Needs from the project adds one sentence: `Build what HANDOFF.md lists under Needs from the project, each the way the product builds such things, with its tests.`
