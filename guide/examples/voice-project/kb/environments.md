# Environments

<!-- EXAMPLE: what one project added to the core skeleton of kb/environments.md on a cloud stack (AWS, LiveKit Cloud).
     Headings and table heads only. -->

Added on top of the core sections:

## Environments

The core table with the cloud columns. Account names differ between the sources, and the profile name the repositories expect differs from the one on the developer's machine: both cost time once and got a column.

| Environment | AWS account ID | Account names in the sources | Region | Profile the repositories expect | Profile on this machine | How it is deployed | Source |
|---|---|---|---|---|---|---|---|

## What runs where

One column per environment, so that a name seen in a log can be placed.

| Component | Name or pattern | dev | stage | prod | Source |
|---|---|---|---|---|---|

## The media service (LiveKit Cloud)

A vendor console that holds state no repository shows got a section of its own, read through the vendor's read tools and dated.

| Object | Name | ID | State on YYYY-MM-DD |
|---|---|---|---|

## Where to look

The core table with the join key: the one ID that ties a call to its logs and traces.

| Question | Where | Join key or note | Source |
|---|---|---|---|

## What Claude may read, and how

The `Needs` values of this table and of the check matrix in a repository note (`kb/repos/<repo>.md` §Commands) on this stack: `offline`, `network`, `company network`, `cloud sign-in <account>`, `secrets`, `not verified`.
