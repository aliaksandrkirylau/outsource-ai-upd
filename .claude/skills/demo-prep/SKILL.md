---
name: demo-prep
description: >-
  Prepares the regular demo for the customer as a run sheet: the commands to
  start, the steps to click through with what to say at each, and the commands to
  stop. Use the day before or on the day of the demo, or when the developer asks,
  in any language, to prepare the demo.
argument-hint: "[YYYY-MM-DD of the demo, default the next demo in the plan]"
---

# /demo-prep

Demo date: `$ARGUMENTS`, or the next date in the `Demo` column of `kb/delivery-plan.md` §Weeks and demos that is not marked held. Files in English; reply in the developer's language (`CLAUDE.md` §Always).

The developer runs the demo alone and wants a run sheet to follow: what to type, what to click, one line on what to say. No background, no analysis. The developer asks when more is needed. Follow `.claude/rules/writing-style.md` (§Text the developer reads).

## Gather

- `kb/delivery-plan.md`: this week's row ("What the demo shows"), tasks `done` since the previous demo.
- Final reports of those tasks (`kb/tasks/`): what works, the manual checks, what is not built.
- `kb/prep/demo.md` from the previous demo, if it exists: reuse the start, sign-in and stop commands that still hold. Check each reused command against `product/CLAUDE.md` §Commands and `local/`; never copy one blindly.
- `kb/open-questions.md`: `open`, `sent` or `deferred` rows that the demo is a good moment to settle.

## Produce `kb/prep/demo.md` (overwrite)

Header `# Demo <date>`, then only these parts:

1. **Before**: numbered, one command per code block, in order: start the stack, seed data, the check that it is ready. Then the browser setup in one line.
2. **Show**: numbered steps. Each step is one line: who is signed in, what to open or click, then `Say:` with one short phrase. Anything to paste (test user data, a link) sits in a code block right under its step. Include one step that shows a refusal for anything about access. A step that depends on something not ready is marked `(skip if ...)`.
3. **Live part** (only if the customer's people try the product themselves during the demo, for example through a tunnel to the local stack): the commands to switch, the link and the message to paste into the meeting chat, the commands to give access. Same shape as part 2.
4. **After**: the commands to stop whatever was started for the demo (a tunnel, a demo mode) and return the stack to its normal mode.
5. **If asked**: at most 5 bullets on what is not built yet and when it comes.
6. **Ask the customer**: at most 3 questions worth settling at the demo, words first, the ID in brackets.

Nothing else goes into the file. Only on the developer's request: lists of what works and what is next, a week summary for the chat, a comparison with a customer document, a table of decisions needed.

Target size: one page for parts 2, 5 and 6 together. Commands are exact and copy-paste ready: no placeholders except a person's email.

## Dry run (only when the developer asks)

Run parts 1 and 2 against the local stack. Fix the run sheet where a step or command is wrong. Report in the reply which steps passed and which changed; do not write results into the file.

## Reply (the developer's language, short)

The path of the run sheet, what the demo shows in 2 to 3 lines, and anything that can break it, each with what to do. If `/checkup` has not run this week, say so in one line.

## Never

Promise features that are not done; send anything to the customer; write a Prep section into `kb/meetings/`.
