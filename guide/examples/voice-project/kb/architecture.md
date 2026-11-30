# Architecture

<!-- EXAMPLE: what one project added to the core skeleton of kb/architecture.md for a realtime voice product.
     Headings and table heads only. The core file keeps Components, Flows, Contracts, Data and state, Configuration, What is changing. -->

Added on top of the core sections:

## Channels

The product reaches its users over several channels that end in the same agent orchestrator, so the channels got a table of their own.

| Channel | Entry point | Path to the orchestrator | State | Source |
|---|---|---|---|---|

## Flows

One heading per flow that tasks keep touching, each a numbered list of hops with a source per hop:

- `## Flow: a messaging turn`
- `## Flow: a voice call`
- `## Flow: handover to a human`
- `## Authentication of the customer`

## Sessions, memory and state

The core table `Data and state` with two more columns, because retention and the join key decide what a log search can find.

| What | Where | Key | Retention | Source |
|---|---|---|---|---|

## Contracts between components

The core table with an `Auth` column: most defects between two services were about who may call what.

| Caller | Callee | Protocol and endpoint or action | Auth | Defined in | Source |
|---|---|---|---|---|---|

## Configuration model

Each service merges several configuration sources. The order is a fact agents need before they call a value "the" value.

| Service | Chain, later wins | Source |
|---|---|---|
