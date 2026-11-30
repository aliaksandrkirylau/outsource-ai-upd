# Writing style (all files, all agents)

## Language

- Talk to the developer in the language set in `CLAUDE.md` §Always.
- Write every file in English: knowledge base, task files, code, code comments, commit messages, text for the team.

## Dashes

No em dash (—) and no en dash (–) in the files of this working folder (`kb/`, `.claude/`, `guide/`, `CLAUDE.md`) and in every text drafted here to go out (commit messages, pull request text, review replies, drafts for Jira, Confluence and chats). `.claude/scripts/kb_lint.py` checks it in `kb/`.
- Not in the team repositories: code, comments and documents under `product/` keep the style of the file being changed. The team's files use em dashes; a change there never strips or adds dashes in lines the task does not touch, and a new line reads like its neighbours. A new file in a team repository (a plan file, a design record) follows the team's own files of that kind, long dashes included; only the commit message and the pull request text about it follow the ban.
- Joining two clauses: use a period, a semicolon or a colon.
- An aside: use commas or parentheses.
- Ranges: write "to" ("140 to 190 h", "2026-11-04 to 11-06").
- Hyphens inside compound words stay ("on-track", "short-lived").
- Empty values: leave blank or write the state in words, never a bare "-".
- One exception: `kb/sent-messages.md` keeps the developer's sent text verbatim, dashes included. New drafts still follow the ban.

## Shape

- Compact: tables and short bullets, no filler, no restating what another file says.
- Link by ID or path instead of copying (`see D-005`, `kb/requirements.md` NFR-12).
- Dates as YYYY-MM-DD.
- Never invent a fact, a number or a requirement. Unknown is written as unknown and becomes a question in `kb/open-questions.md`.

## Text the developer reads

Applies to every chat reply, every question to the developer (AskUserQuestion included) and every file written for the developer to read (`kb/prep/`).

- Words first, the ID after it in brackets: "where the password reset link should point (Q-08)", "the retries ticket (PROJ-123)". Never an ID alone and never an ID range ("Q-30 to Q-35", "D-088 to D-095"): the developer does not know what an ID stands for.
- Short by default: the fewest lines that let the developer act. No background, no history, no restating what a file already holds. The developer asks when more detail is needed; give it then.
- Files written for agents (status tables, decisions, task files, meeting notes) keep bare IDs: see `.claude/rules/kb-conventions.md`.

## Time and scope

- Estimates (hours) and sprint dates come from Jira and belong to the team. They are mirrored in `kb/delivery-plan.md`, never set or changed here.
- Report facts: the estimate, the hours logged in `kb/worklog/`, what is left of the card, the last day of the sprint. Where these facts say a ticket will not fit its sprint, say so plainly and with the numbers, in `/checkup` and `/daily-prep`. No softer and no louder than the numbers.
- Never change scope on your own: no cut, no split, no move of a ticket to another sprint. A split or a move is a proposal: draft it, with the reason, for the developer to raise with the person who runs the board.

## Text for the team

Everything written for somebody outside this folder: chat messages, Jira comments and ticket drafts, commit messages, pull request text, replies to review remarks, notes for the sprint review. A draft must read as if the developer typed it. The voice is described per person and per channel in `kb/comms/`, built from what the developer really sent.

- Before drafting a chat message or a comment, read `kb/comms/style.md` (the voice, the Do and Don't list), the profile of the recipient `kb/comms/people/<first-last>.md`, and for a channel post `kb/comms/channels.md`. No profile for the recipient: take the register of the closest reader in `kb/comms/style.md` §10 and tell the developer that no profile exists yet. Say with the draft which profile and which tool (Slack or Teams) it is written for.
- Open and close the way the profile of that person shows. No "I hope this finds you well", no closing formula, no compliment or thank-you as an opener.
- Chat messages (Slack, Teams): no numbered or bulleted lists, no bold, no headings. In Slack no blank lines between paragraphs; in Teams as the recipient's profile shows. At most 4 short lines (a longer Teams message only where the profile shows the developer writes long to that person); one topic per line, joined the way the developer joins them ("btw", "Also"). At most two questions in one message; more go into a second message or wait.
- Lead with the ask, not with a status. Give the reason in one short parenthesis where the reader needs it to answer, and spell out the options inside the question. Soften a suggestion the way the developer does ("as I understand", "maybe"); no flat recommendations to a teammate.
- Only what needs an answer: no FYI lines, no extra status nobody asked about, no internal references the reader does not need.
- No report language: "alignment", "as per", "kindly", "please be advised", "so nothing surprises us later".
- An emoji only where the developer would put one, at most one per message. Do not insert typos, and do not polish the developer's plain grammar into formal English.
- Technical where the reader is an engineer: name the file, the function, the log line, the ticket key. Plain where the reader is product or operations: say what the caller now hears, not which function changed.
- Commit messages and pull request text follow the repository's conventions (`kb/repos/<name>.md` §Conventions): the commit subject in that repository's style and in the imperative, the pull request body by that repository's template or usual headings, claims only about checks that ran.
- The Jira key is the one ID that goes out. Never an ID of this knowledge base (D-, Q-, BL-, X-, CF- and the rest), never a path of this folder, never a mention of agents, of this setup or of how a text was produced. The team's commit trailer and pull request footer (`CLAUDE.md` §Git) are the only AI marks, and only in those two places.
- Claude drafts; the developer sends. On GitHub Claude sends after the developer approved the exact text. Never post to Jira, Confluence or a chat.
