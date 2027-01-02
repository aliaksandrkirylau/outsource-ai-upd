# Briefs of `/task`

Fill the `<...>`, drop a line that does not apply, add only what this round needs. A brief names files and sections, it never pastes their contents, and it never repeats what the agent's own file says. No extra checks out of curiosity: a check goes into a brief only when its result can change the verdict.

After a blocking round (`RETURN` or `DEFECT`) the coder is always a new agent: the card holds what it needs, and the context of the round that failed stays behind. Every other later round (notes alone, the developer's remarks, a planner revision, the reviewer and the tester on a delta) goes to the agent that did the last round (SendMessage) while it is still there: it knows the code already. Otherwise launch a new one with the same brief. The coder's model changes to Opus: always a new one, a running agent keeps its model.

## planner

```
Task T-NNN: <title>. Card: <new | revise kb/tasks/T-NNN-slug.md>.
Plan row and requirements: <FR-NN, ...>. Decisions in force here: <D-NNN, ...>. Questions and risks: <Q-NN, R-NN>.
Backlog rows of this task: <BL-NN>. Code: <product/ paths>.
<Revise: the developer's corrections | the points of the card review | the answer to Q-NN.>
<An earlier run may have been cut off: look at what is there first.>
```

## reviewer: card review (Risk: high, before checkpoint 1)

```
Card review of kb/tasks/T-NNN-slug.md. The sign that makes it high: <sign>. Code it touches: <paths>.
```

## coder

```
Card: kb/tasks/T-NNN-slug.md. Round <N>. Risk: <level>. Model: <sonnet | opus>.
<Later round, all in one list: RETURN points | DEFECT reproductions | notes of the reviewer | the developer's remarks.>
<An earlier run may have been cut off: look at the working tree first.>
```

## reviewer

```
Card: kb/tasks/T-NNN-slug.md. Round <N>. Risk: <level>. Base commit: <hash>.
<Later round: only the delta; points to confirm: <list>.>
<Risk small: there is no tester, confirm the criteria too.>
Attacks that fit this change: <one to three: hostile input | repeat and order | two at once | failure in the middle>.
```

## tester

```
Card: kb/tasks/T-NNN-slug.md. Round <N>. Risk: <level>.
Criteria with check: risk: <AC-N, ...>. Cannot be reached from here: <systems>.
<Later round: the defects or notes to confirm: <list>; the criteria the change can touch: <AC-N>.>
```

## docs-keeper

The briefs are fixed words: the table of `.claude/agents/docs-keeper.md` §Card status and plan row.
