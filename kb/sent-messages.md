# Sent messages

Purpose: the developer's messages to teammates and stakeholders exactly as sent (chat, Jira comments, mail). Two uses: the record of what was really asked or said, and the tone reference for every draft. `kb/people.md` (column `How to write`) and `kb/comms.md` §General style are short summaries of this file; where they disagree with it, this file is right.
Written by: `/process-meeting` (every message the developer confirms as sent, pasted text only), `/daily-prep` (after the developer confirms sending). Last updated: YYYY-MM-DD.

Append-only, newest at the bottom. Text is verbatim: never corrected, never reworded, the dash ban does not apply here. Only a text the developer confirmed as sent is recorded; a draft is never an entry. If the developer confirms a message without giving its text, add the entry with "text not given".
Entry: `### YYYY-MM-DD: <to whom>, <channel>`, an optional `Questions:` line with the Q-NN it covers, then the text in a code block.
Read for tone: the last 5 entries, and the entries to the same person (`grep -n "^### .*<name>" kb/sent-messages.md`). Seed this file on day one with a few real messages of the developer, so the first drafts already sound right. Empty is normal on a new team: drafts then follow `.claude/rules/writing-style.md` §Text for the team and say that no reference exists yet.
