# Team skills

Purpose: the one table that says which skills of the team repositories agents may use from this working folder, and which never. The notes `kb/repos/<repo>.md` §Team rules for agents point here and hold no verdict of their own.
Written by: `/claude-setup` only. Last updated: YYYY-MM-DD.

- `use`: the skill may be used without a question. `ask`: the developer is asked every time. `never`: the skill is not used.
- `never` is fixed for every skill that writes to the tracker or to GitHub, publishes or deploys (`CLAUDE.md` §Hard limits): no row can lift it.
- A skill of a team repository that has no row asks.
- Source of every row: the skill's own `SKILL.md` in the clone, read before the verdict is given.

| Skill | Repositories | Verdict | Why |
|---|---|---|---|
<!-- | `<skill name>` | <repo>, <repo> | use, ask or never | <what the skill writes or reaches, in one sentence> | -->
