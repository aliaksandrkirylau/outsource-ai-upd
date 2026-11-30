# Sources index

Purpose: one ID per source document, so every fact in `kb/` can cite where it comes from.
Written by: `/process-meeting` (new and re-read documents). Last updated: 2026-11-30.

Cite as `S-NN §<section>` for documents and `S-NN HH:MM:SS` for a transcript (the timestamp of the block).
Originals in `docs/` are read-only. Files here are text extracts for agents; if one conflicts with its original, the original wins. Extract header: `kb/templates.md`.

## Priority when sources conflict

1. Customer documents and the kick-off, the newest version first.
2. Our estimate.
3. Our prototype or presale material (expectations only).

Never resolve a conflict silently: log it in `kb/discrepancies.md`.
This order decides what the product should do. For what it does today the code in `product/` is the source (`kb/README.md`).

## Index

`Date`: the date or version the document itself states; if it states none, `undated, received YYYY-MM-DD`. `Read on`: the day its extract was made or last refreshed (for a text original, the day it was read). `Extract`: the path of the extract in `kb/sources/`; for a Markdown or plain text original, `none (text original)`: agents read the file in `docs/`. An original in `docs/` that is newer than `Read on` is stale here: run `/process-meeting` on it again.

| ID | Source | Kind | Date | Read on | Extract | Authoritative for |
|---|---|---|---|---|---|---|
