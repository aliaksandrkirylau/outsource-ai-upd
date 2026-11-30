# Inbox digests

Purpose: what the inbox monitor found in the developer's Slack and Teams conversations, one file per day (`kb/inbox/YYYY-MM-DD.md`), waiting for `/process-meeting inbox` to apply it. A digest is a source with a time, not a home of facts: facts move to their home file through `/process-meeting`, never straight from here.
Written by: inbox-monitor (appends entries), `/process-meeting` (adds the `processed` mark only). Last updated: 2026-11-26.

## Day file

```
# Inbox YYYY-MM-DD

Purpose: messages of the day that matter for the work, found by the inbox monitor.
Written by: inbox-monitor; /process-meeting adds processed marks. Last updated: YYYY-MM-DD.

## Entries

- HH:MM | <tag> | <tool and conversation> | <author> | <one or two sentences, paraphrased; the developer's own words verbatim in quotes> | <message link or ts>
```

One line per message or per thread update, oldest first, appended by every run. Times are local (the developer's time zone).

| Tag | When |
|---|---|
| urgent | Needs the developer now: a direct question or mention to the developer, a reply in a thread the developer is in, a claim of dev or stage while the developer works there, an incident or a broken deploy of the voice gateway or LiveKit, a reviewer's request on the developer's pull request. Also raises a banner |
| needs-reply | Somebody asked the developer something that can wait a few hours |
| answer | An answer to something the developer asked (an open question, a review, an access request) |
| fact | A new fact for the work: a decision, a date, an owner, a change to an environment, a release step |
| sent | A message the developer sent (it is also appended verbatim to `kb/sent-messages.md`) |
| fyi | Worth a glance, no action |

Not recorded: bots and broadcast posts that do not touch the voice work, social posts, OOO notes of people the developer does not work with, joins and reactions.

`/process-meeting inbox` applies every entry without a mark and then adds ` processed YYYY-MM-DD` at the end of its line. Nothing else in a digest is ever changed.
