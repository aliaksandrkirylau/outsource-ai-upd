# Repository map

Purpose: which team repositories exist, where the clones are, the short name used in citations (`<repo>`), and the branch facts every git step needs. Details per repository: `kb/repos/<repo>.md`.
Written by: docs-keeper, `/checkup`. Last updated: YYYY-MM-DD.

## Cloned

`GitHub`: `<org>/<repo>` in the organisation of `CLAUDE.md` §Project. `Protected branches`: never pushed to. The guard enforces the patterns of `protected_branches` in `.claude/hooks/guard_config.json`: every branch named here must match one of them.
Cells: `Path` `product/<repo>/`; `Notes file` `kb/repos/<repo>.md`; several branches comma separated, globs as in `protected_branches`; `Source` where the branch facts were read (the repository's settings, its rule files). A fact not known yet: `unknown (Q-NN)`.

| Short name | Path | GitHub | Base branch for tasks | PR target | Protected branches | Notes file | Source |
|---|---|---|---|---|---|---|---|

## What GitHub itself enforces

What the server refuses whatever a session does. Everything else is held only by this folder's rules. `Approvals`: the number required; `Binds admins`: `yes` or `no`; a cell not seen: `unknown`.

| Short name | Branch | Approvals | Required checks | Binds admins | Force push, deletion |
|---|---|---|---|---|---|

## Not cloned

| Repository | What it is | Source |
|---|---|---|
