# Writing style (all files, all agents)

## Language

- Talk to the developer in the language set in `CLAUDE.md` §Always.
- Write every file in English: knowledge base, task files, code, code comments, commit messages, text for the customer.

## Dashes

No em dash (—) and no en dash (–) anywhere in written English. This is a house rule that applies to every file; `.claude/scripts/kb_lint.py` checks it in `kb/`.
- Joining two clauses: use a period, a semicolon or a colon.
- An aside: use commas or parentheses.
- Ranges: write "to" ("140 to 190 h", "2026-11-04 to 11-06").
- Hyphens inside compound words stay ("on-track", "short-lived").
- Empty values: leave blank or write the state in words, never a bare "-".
- One exception: `kb/sent-messages.md` keeps the developer's sent text verbatim, dashes included. New drafts still follow the ban.

## Shape

- Compact: tables and short bullets, no filler, no restating what another file says.
- Link by ID or path instead of copying (`see D-005`, `kb/requirements.md` FR-12).
- Dates as YYYY-MM-DD.
- Never invent a fact, a number or a requirement. Unknown is written as unknown and becomes a question in `kb/open-questions.md`.

## Text the developer reads

Applies to every chat reply, every question to the developer (AskUserQuestion included) and every file written for the developer to read (`kb/prep/`, the `For the customer` part of a worklog).

- Words first, the ID after it in brackets: "where the password reset link should point (Q-08)", "the checkout redesign task (T-026)". Never an ID alone and never an ID range ("Q-30 to Q-35", "D-088 to D-095"): the developer does not know what an ID stands for.
- Short by default: the fewest lines that let the developer act. No background, no history, no restating what a file already holds. The developer asks when more detail is needed; give it then.
- Files written for agents (status tables, decisions, task files, meeting notes) keep bare IDs: see `.claude/rules/kb-conventions.md`.

## Time and scope

- Estimates and dates in days only help to lay the work out over the days. They are never a limit.
- Never propose to cut scope, to split a task, or to move work out because of a date, an estimate or a count of remaining days. Never report the project as behind or at risk because of such a count. The developer keeps the full scope and decides the pace.

## Text for the customer

A draft must read as if the developer typed it. The tone is the one `kb/sent-messages.md` shows; until it has entries (an empty file is normal on day one), assume friendly and informal.

- Before drafting any message, read `kb/sent-messages.md`: the developer's real sent messages are the reference for tone, length and structure. Match them.
- Open the way the developer does (for example "Hey Sam!" or "Hi @channel,"). No "I hope this finds you well", no closing formula.
- Conversational wording with contractions: "I'll give it a try today", "One quick question", "My suggestion would be". Ask questions the way people talk: "Will a simple link work for now, or are we planning to build the full flow?".
- Keep one short sentence of context where the reader needs it to answer. Do not attach a justification and a recommendation to every point.
- One message, at most 5 points. More points go into a second message or wait for another day. A numbered point starts with its topic ("Updated UI Kit: when do you expect the final version?").
- No report language: "alignment", "as per", "kindly", "please be advised", "so nothing surprises us later".
- An emoji only where the developer would put one, at most one per message.
- Non-technical when the reader is business (worklog, status, demo summary): say what the user can now do, not which library was used.
- Never mention task IDs, agents, Claude, AI tooling or internal file names.
- Claude drafts; the developer sends. Claude never posts to a chat, a tracker or email.
- Channel email (`CLAUDE.md` §Project): the same rules; a draft is one email with a short subject line, opens with the addressee's name and ends with the developer's first name, unless the sent emails show another habit.
