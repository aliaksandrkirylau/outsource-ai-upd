# File templates

Purpose: the structure of the dated files that have no file of their own to copy on a new project: a worklog day, a meeting record, a source extract. Once real files exist, they follow the same structure.
Written by: `/claude-setup` (structure only). Last updated: 2026-11-30.

Labels are grepped: keep them character-exact. The task card has its own template: `kb/tasks/_template.md`.

## Worklog day: `kb/worklog/YYYY-MM-DD.md`

```
# YYYY-MM-DD

- Hours: <set only by /worklog: the working-day value in CLAUDE.md §Project, or 0; empty until then>
- Day: <weekday>, working day | day off

## For the customer

- <one plain sentence per piece of work: what users can now do, what was prepared, which meeting took place>

## Refs

Refs: <task IDs, meeting files, decision IDs: for agents only>
```

## Meeting record: `kb/meetings/YYYY-MM-DD-<type>.md`

`<type>`: `daily`, `demo`, `kickoff`, `answers` (customer answers on a day without a meeting file), or a short word for another call.

```
# YYYY-MM-DD: <Daily | Demo | title>

- Type: <daily | demo | answers | ...>
- Time: <start, time zone, length>
- Attendees: <names>

## Notes

Processed: YYYY-MM-DD. Inputs: <the transcript or notes, copied as received to docs/meetings/...>.

### What happened

- <topic (HH:MM:SS to HH:MM:SS): what was said, by whom>

### Answers

| Q | Answer | Source |
|---|---|---|

### Customer decisions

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
- Kind: <customer document | our estimate | prototype | ...>, <format>, <version and date>
- Authoritative for: <which facts this source decides>
- Extracted: YYYY-MM-DD (the same date as `Read on` in the index) with `.claude/skills/process-meeting/scripts/extract.py`. Generated text: if it conflicts with the original, the original wins.

---
<the extracted text>
```
