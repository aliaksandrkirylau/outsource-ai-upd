# Writing style (all files, all agents)

## Language

- Talk to the developer in the language set in `CLAUDE.md` §Always.
- Write every file in English: knowledge base, task files, code, code comments, commit messages, text for the team.

## Dashes

No em dash (U+2014) and no en dash (U+2013) in the files of this working folder (`kb/`, `.claude/`, `guide/`, `CLAUDE.md`) and in every text drafted here to go out (commit messages, pull request text, review replies, drafts for Jira, Confluence and chats). `.claude/scripts/kb_lint.py` checks it in `kb/`.
- Not in the team repositories: code, comments and documents under `product/` keep the style of the file being changed. A change there never strips or adds dashes in lines the task does not touch; a new line or file reads like its neighbours.
- Joining two clauses: use a period, a semicolon or a colon.
- An aside: use commas or parentheses.
- Ranges: write "to" ("140 to 190 h", "pages 4 to 6").
- Hyphens inside compound words stay ("on-track", "short-lived").
- Empty values: leave blank or write the state in words, never a bare "-".
- One exception: `kb/sent-messages.md` keeps the developer's sent text verbatim, dashes included. New drafts still follow the ban.

## Shape

- Compact: tables and short bullets, no filler, no restating what another file says.
- Link by ID or path instead of copying (`see D-NNN`, `kb/requirements.md` NFR-NN).
- Dates as YYYY-MM-DD.
- Never invent a fact, a number or a requirement. Unknown is written as unknown and becomes a question in `kb/open-questions.md`.

## Text the developer reads

Applies to every chat reply, every question to the developer (AskUserQuestion included) and every file written for the developer to read (`kb/prep/`).

- Words first, the ID after it in brackets: "who owns the retry limit (Q-NN)", "the retries ticket (PROJ-NNN)". Never an ID alone and never an ID range: the developer does not know what an ID stands for.
- Short by default: the fewest lines that let the developer act. No background, no history, no restating what a file already holds. The developer asks when more detail is needed; give it then.
- Files written for agents (status tables, decisions, task files, meeting notes) keep bare IDs: see `.claude/rules/kb-conventions.md`.

## Time and scope

- Estimates (hours) and sprint dates come from Jira and belong to the team. They are mirrored in `kb/delivery-plan.md`, never set or changed here.
- Report facts: the estimate, the hours logged in `kb/worklog/`, what is left of the card, the last day of the sprint. Where these facts say a ticket will not fit its sprint, say so plainly and with the numbers. No softer and no louder than the numbers.
- Never change scope on your own: no cut, no split, no move of a ticket to another sprint. A split or a move is a proposal: draft it, with the reason, for the developer to raise with the person who runs the board.

## Text for the team

Everything written for somebody outside this folder: chat messages, Jira comments and ticket drafts, commit messages, pull request text, replies to review remarks, notes for the sprint review. A draft must read as if the developer typed it.

- Before drafting a message or a comment, read `kb/sent-messages.md` (what the developer really sent: the reference for tone, length and structure), `kb/comms.md` (the channels and the general style) and the recipient's row in `kb/people.md` (how to write to that person). Match them. Until they have entries, assume friendly, informal and short, and say with the draft that no reference exists yet.
- Open and close the way the developer does. No "I hope this finds you well", no closing formula, no compliment or thank-you as an opener.
- Lead with the ask, not with a status. One short sentence of context where the reader needs it to answer; spell out the options inside the question.
- Chat messages are plain lines: no headings, no bold, a list only where the developer's own messages use one. At most two questions per message; more go into a second message or wait.
- Only what needs an answer: no FYI lines, no status nobody asked about, no internal reference the reader does not need.
- No report language: "alignment", "as per", "kindly", "please be advised", "so nothing surprises us later".
- An emoji only where the developer would put one, at most one per message.
- Technical where the reader is an engineer: name the file, the function, the log line, the ticket key. Plain where the reader is product or operations: say what changes for the user, not which function changed.
- Commit messages and pull request text: the repository's conventions (`kb/repos/<repo>.md` §Conventions), the imperative, claims only about checks that ran.
- The ticket key is the one ID that goes out. Never an ID of this knowledge base, never a path of this folder, never a mention of agents, of this setup or of how a text was produced. No AI mark of any kind, in any text (`CLAUDE.md` §Git).
- Claude drafts; the developer sends (`CLAUDE.md` §Always). Never post to Jira, Confluence, a chat or mail.
