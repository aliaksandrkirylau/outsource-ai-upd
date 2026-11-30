# File templates

Purpose: the structure of the dated files that have no file of their own to copy on a new project: a worklog day, a meeting record, a source extract. Once real files exist, they follow the same structure.
Written by: `/claude-setup` (structure only). Last updated: YYYY-MM-DD.

Labels are grepped: keep them character-exact. The task card has its own template: `kb/tasks/_template.md`.

## Worklog day: `kb/worklog/YYYY-MM-DD.md`

```
# YYYY-MM-DD

- Hours: <the day's total as the developer gave it; else the working-day value in CLAUDE.md §Project with `proposed` after it; 0 on a day off; empty until /worklog runs>
- Day: <weekday>, working day | day off

## By ticket

| Ticket | Hours | What was done |
|---|---|---|
| PROJ-NNN | <hours, with `proposed` after the number until the developer confirmed it> | <a few words> |
| no ticket | | <meetings, reviews for others, onboarding> |

## Summary

- <one plain sentence per piece of work, for a teammate: what moved, what was found, what is blocked and on whom>

## Refs

Refs: <task files, meeting files, pull requests: for agents only>
```

## Meeting record: `kb/meetings/YYYY-MM-DD-<type>.md`

`<type>`: `daily`, `refinement`, `review`, `retro`, `answers` (answers from teammates on a day without a meeting file), or a short word for another call.

```
# YYYY-MM-DD: <Daily | Sprint review | title>

- Type: <daily | refinement | review | retro | answers | ...>
- Time: <start, time zone, length>
- Attendees: <names>

## Notes

Processed: YYYY-MM-DD. Inputs: <the transcript or notes, copied as received to docs/meetings/...>.

### What happened

- <topic (HH:MM:SS to HH:MM:SS): what was said, by whom>

### Answers

| Q | Answer | Source |
|---|---|---|

### Team decisions

### New facts

### Scope requests

### Action items

| Owner | Action | Due |
|---|---|---|

### Risks and conflicts
```

Something learned later the same day goes under a new dated sub-heading of the same file (`### <topic> (recorded YYYY-MM-DD)`).

## Source extract: `kb/sources/S-NN-<slug>.md`

```
# S-NN: <document title>

- Source ID: S-NN
- Original: `docs/<path as received>`
- Kind: <team document | export | meeting material | ...>, <format>, <version and date>
- Authoritative for: <which facts this source decides>
- Extracted: YYYY-MM-DD with `.claude/skills/process-meeting/scripts/extract.py`. Generated text: if it conflicts with the original, the original wins.

---
<the extracted text>
```
